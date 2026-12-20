"""File transactionnelle des mises à jour, consommée après la réponse HTTP."""

from sqlalchemy import select

from .database import Candidate, Config, Job, Session, UpdateEvent, now


def enqueue(db, kind, item_id):
    event = UpdateEvent(kind=kind, item_id=item_id, status="En attente", attempts=0)
    db.add(event)
    return event


def consume(event_id):
    from .main import match_for

    with Session() as db:
        try:
            event = db.scalar(
                select(UpdateEvent).where(UpdateEvent.id == event_id).with_for_update()
            )
            if not event or event.status == "Terminée":
                return
            cfg = db.scalar(select(Config).order_by(Config.id.desc()).limit(1))
            if event.kind == "candidate":
                c = db.get(Candidate, event.item_id)
                for j in db.scalars(select(Job).where(Job.status == "Ouverte")):
                    match_for(db, c, j, cfg)
            else:
                j = db.get(Job, event.item_id)
                if j.status == "Ouverte":
                    for c in db.scalars(select(Candidate)):
                        match_for(db, c, j, cfg)
            event.status = "Terminée"
            event.finished = now()
            event.attempts += 1
            db.commit()
        except Exception as error:
            db.rollback()
            event = db.get(UpdateEvent, event_id)
            if event:
                event.status = "À reprendre"
                event.attempts += 1
                event.error = type(error).__name__
                db.commit()
            raise
