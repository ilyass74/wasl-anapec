"""Mesure sur une base temporaire, sans écrire dans les dossiers de démonstration."""

import json
import os
import tempfile
import time
from pathlib import Path


def main():
    with tempfile.TemporaryDirectory() as temp:
        os.environ["DATABASE_URL"] = (
            "sqlite:///" + (Path(temp) / "measure.db").as_posix()
        )
        from sqlalchemy import func, select

        from backend.app.catalog import Skill
        from backend.app.database import Candidate, Company, Job, Session, User, engine
        from backend.app.main import bootstrap, migrate, ranked
        from pipelines.seed import seed

        try:
            with Session() as db:
                start = time.perf_counter()
                migrate()
                seed(db, full=True)
                bootstrap(db)
                counts = {
                    cls.__tablename__: db.scalar(select(func.count()).select_from(cls))
                    for cls in (Candidate, Company, Job, Skill)
                }
                counts["conseillers"] = db.scalar(
                    select(func.count(User.id)).where(User.role == "advisor")
                )
                setup = time.perf_counter() - start
                start = time.perf_counter()
                result = ranked(db, None, db.get(Job, 1), 0, 25)
                seconds = time.perf_counter() - start
                assert (
                    counts["candidates"] == result["total"] == 1000
                    and counts["jobs"] == 300
                    and counts["companies"] == 50
                    and counts["conseillers"] == 20
                    and counts["skills"] >= 150
                )
                report = dict(
                    volumes=counts,
                    initialisation_s=round(setup, 2),
                    classement_1000_profils_s=round(seconds, 3),
                    paires_par_s=round(1000 / seconds, 1),
                    modele=os.getenv("MATCH_ENCODER", "lexical"),
                    stockage="SQLite temporaire",
                )
                Path("docs/benchmark-volume.json").write_text(
                    json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
                )
                print(report)
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
