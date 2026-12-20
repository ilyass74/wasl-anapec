import json
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import select

from ai.matching.engine import VERSION, score
from data.references.occupations import CATALOG

from .database import (
    Application,
    Candidate,
    Feedback,
    Job,
    Match,
    PipelineRun,
    User,
)

REGIONS = json.loads(
    (Path(__file__).resolve().parents[2] / "data/references/regions.json").read_text(
        encoding="utf-8"
    )
)


def register_operations(router, auth, dependency, role, config, job_access, record):
    @router.get("/references")
    def references(u=auth):
        return {
            "regions": REGIONS,
            "skills": sorted(
                {s for _, _, skills in CATALOG for s in skills.split("|")}
            ),
        }

    @router.get("/jobs/{id}/comparison")
    def compare(id: int, first: int, second: int, u=auth, db=dependency):
        role(u, "advisor", "employer", "admin")
        j = record(db, Job, id)
        job_access(u, j)
        if first == second:
            raise HTTPException(422, "Sélectionnez deux profils distincts.")
        cfg = config(db)
        return [
            {"id": c.id, "name": c.name, **score(c, j, cfg.weights, cfg.id)}
            for c in [record(db, Candidate, key) for key in [first, second]]
        ]

    @router.get("/decisions")
    def decisions(u=auth, db=dependency):
        role(u, "advisor", "employer", "admin")
        stmt = (
            select(Feedback, Match, Candidate, Job)
            .join(Match, Match.id == Feedback.match_id)
            .join(Candidate, Candidate.id == Match.candidate_id)
            .join(Job, Job.id == Match.job_id)
        )
        if u.role == "employer":
            stmt = stmt.where(Job.company_id == u.company_id)
        return [
            {
                "name": c.name,
                "candidate_id": c.id,
                "job_id": j.id,
                "title": j.title,
                "decision": f.decision,
                "score": m.detail["score"],
                "created": f.created,
            }
            for f, m, c, j in db.execute(stmt.order_by(Feedback.id.desc()).limit(100))
        ]

    @router.get("/admin/operations")
    def operations(u=auth, db=dependency):
        role(u, "admin")
        return {
            "model": VERSION,
            "users": [
                {"name": x.name, "role": x.role}
                for x in db.scalars(select(User).order_by(User.id))
            ],
            "runs": [
                {
                    "id": r.id,
                    "started": r.started,
                    "finished": r.finished,
                    "state": r.state,
                    "report": r.report,
                }
                for r in db.scalars(
                    select(PipelineRun).order_by(PipelineRun.id.desc()).limit(20)
                )
            ],
        }

    @router.get("/candidates/{id}/notifications")
    def updates(id: int, u=auth, db=dependency):
        role(u, "candidate")
        if u.candidate_id != id:
            raise HTTPException(403, "Ce suivi est privé.")
        stmt = (
            select(Application, Job)
            .join(Job)
            .where(Application.candidate_id == id)
            .order_by(Application.updated.desc())
            .limit(50)
        )
        return [
            {"id": a.id, "title": j.title, "status": a.status, "updated": a.updated}
            for a, j in db.execute(stmt)
        ]
