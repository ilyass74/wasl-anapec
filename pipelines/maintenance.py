"""Exécuter une fois ou chaque nuit, un seul ordonnanceur par installation."""

import argparse
import hashlib
import logging
import time
from datetime import timedelta

from sqlalchemy import delete, select, text, update

from ai.embeddings.local import ENABLED, embed, version
from ai.matching.engine import job_text, profile_text
from backend.app.database import (
    Candidate,
    Job,
    PipelineRun,
    Session,
    Token,
    UpdateEvent,
    engine,
    now,
)

log = logging.getLogger("maintenance")


def refresh(db):
    updated = missing = seen = 0
    if ENABLED and engine.dialect.name == "postgresql":
        db.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        db.execute(
            text(
                "CREATE TABLE IF NOT EXISTS search_vectors(kind "
                "varchar(20), item_id integer, model varchar(90), "
                "fingerprint varchar(64), embedding vector(384), PRIMARY "
                "KEY(kind,item_id,model))"
            )
        )
        db.execute(
            text(
                "CREATE INDEX IF NOT EXISTS search_vector_cos ON "
                "search_vectors USING hnsw (embedding vector_cosine_ops)"
            )
        )
    for kind, cls in [("candidate", Candidate), ("job", Job)]:
        for obj in db.scalars(select(cls)):
            seen += 1
            missing += int(not obj.skills or not obj.city)
            if not ENABLED or engine.dialect.name != "postgresql":
                continue
            body = profile_text(obj) if kind == "candidate" else job_text(obj)
            sig = hashlib.sha256(body.encode()).hexdigest()
            key = {"kind": kind, "id": obj.id, "model": version()}
            old = db.execute(
                text(
                    "SELECT fingerprint FROM search_vectors WHERE "
                    "kind=:kind AND item_id=:id AND model=:model"
                ),
                key,
            ).scalar()
            if old == sig:
                continue
            db.execute(
                text(
                    "INSERT INTO search_vectors(kind,item_id,model,"
                    "fingerprint,embedding) VALUES (:kind,:id,:model,:sig,"
                    "cast(:vec as vector)) ON CONFLICT(kind,item_id,model) "
                    "DO UPDATE SET fingerprint=excluded.fingerprint,"
                    "embedding=excluded.embedding"
                ),
                dict(**key, sig=sig, vec=str(embed(body).tolist())),
            )
            updated += 1
    closed = db.execute(
        update(Job)
        .where(Job.status == "Ouverte", Job.deadline < now())
        .values(status="Clôturée")
    ).rowcount
    expired = db.execute(delete(Token).where(Token.expires < now())).rowcount
    return {
        "offres_cloturees": closed,
        "examines": seen,
        "profils_ou_offres_incomplets": missing,
        "vecteurs_actualises": updated,
        "sessions_expirees": expired,
    }


def run():
    with Session() as db:
        task = PipelineRun(started=now(), state="En cours")
        db.add(task)
        db.commit()
        try:
            from backend.app.events import consume

            pending = list(
                db.scalars(
                    select(UpdateEvent.id).where(
                        UpdateEvent.status != "Terminée", UpdateEvent.attempts < 5
                    )
                )
            )
            for event_id in pending:
                consume(event_id)
            task.report = refresh(db)
            task.state = "Terminée"
            task.finished = now()
            db.commit()
            log.info("Contrôle terminé %s", task.report)
            return task.report
        except Exception as e:
            db.rollback()
            task.state = "Échec"
            task.report = {"erreur": type(e).__name__}
            task.finished = now()
            db.commit()
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--nightly", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    if not args.nightly:
        print(run())
    else:
        while True:
            for attempt in range(3):
                try:
                    run()
                    break
                except Exception:
                    log.exception("Échec du traitement")
                    time.sleep(30 * (attempt + 1))
            t = now()
            time.sleep(
                (
                    (t + timedelta(days=1)).replace(
                        hour=2, minute=0, second=0, microsecond=0
                    )
                    - t
                ).total_seconds()
            )
