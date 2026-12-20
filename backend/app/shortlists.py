from sqlalchemy import Column, DateTime, ForeignKey, select

from .database import Base, Candidate, Job, now


class Shortlist(Base):
    __tablename__ = "shortlists"
    job_id = Column(ForeignKey("jobs.id"), primary_key=True)
    candidate_id = Column(ForeignKey("candidates.id"), primary_key=True)
    created = Column(DateTime, default=now)


def routes(api, auth, dependency, role, record, job_access, commit):
    @api.get("/jobs/{id}/shortlist")
    def shortlist(id: int, u=auth, db=dependency):
        role(u, "employer", "advisor")
        job_access(u, record(db, Job, id))
        rows = db.execute(
            select(Candidate, Shortlist)
            .join(Shortlist, Shortlist.candidate_id == Candidate.id)
            .where(Shortlist.job_id == id)
            .order_by(Shortlist.created.desc())
        )
        return [
            {"id": c.id, "name": c.name, "city": c.city, "created": s.created}
            for c, s in rows
        ]

    @api.put("/jobs/{id}/shortlist/{candidate_id}")
    def add(id: int, candidate_id: int, u=auth, db=dependency):
        role(u, "employer")
        job_access(u, record(db, Job, id))
        record(db, Candidate, candidate_id)
        if not db.get(Shortlist, (id, candidate_id)):
            db.add(Shortlist(job_id=id, candidate_id=candidate_id))
            commit(db, u, f"Présélection sur l’offre {id}")
        return {"selected": True}

    @api.delete("/jobs/{id}/shortlist/{candidate_id}")
    def remove(id: int, candidate_id: int, u=auth, db=dependency):
        role(u, "employer")
        job_access(u, record(db, Job, id))
        entry = db.get(Shortlist, (id, candidate_id))
        if entry:
            db.delete(entry)
            commit(db, u, f"Retrait de la présélection sur l’offre {id}")
        return {"selected": False}
