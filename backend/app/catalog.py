"""Index relationnel des compétences déclarées et recherchées."""

from sqlalchemy import Column, ForeignKey, Integer, String, delete, select
from sqlalchemy.exc import IntegrityError

from ai.matching.engine import norm
from data.references.occupations import CATALOG

from .database import Base, Candidate, Job


class Skill(Base):
    __tablename__ = "skills"
    id = Column(Integer, primary_key=True)
    key = Column(String(140), unique=True, nullable=False)
    label = Column(String(100), nullable=False)


class CandidateSkill(Base):
    __tablename__ = "candidate_skills"
    candidate_id = Column(ForeignKey("candidates.id"), primary_key=True)
    skill_id = Column(ForeignKey("skills.id"), primary_key=True)


class JobSkill(Base):
    __tablename__ = "job_required_skills"
    job_id = Column(ForeignKey("jobs.id"), primary_key=True)
    skill_id = Column(ForeignKey("skills.id"), primary_key=True)


class Occupation(Base):
    __tablename__ = "occupations"
    id = Column(Integer, primary_key=True)
    title = Column(String(160), unique=True, nullable=False)
    description = Column(String(1000), nullable=False)
    source = Column(String(70), default="Référentiel synthétique local")


def lookup_skills(db, labels, known):
    ids = set()
    for label in labels:
        key = norm(label)
        if key not in known:
            skill = db.scalar(select(Skill).where(Skill.key == key))
            if not skill:
                try:
                    with db.begin_nested():
                        skill = Skill(key=key, label=label)
                        db.add(skill)
                        db.flush()
                except IntegrityError:
                    skill = db.scalar(select(Skill).where(Skill.key == key))
            known[key] = skill.id
        ids.add(known[key])
    return ids


def sync_skills(db, row, known=None):
    cls, field = (
        (CandidateSkill, "candidate_id")
        if isinstance(row, Candidate)
        else (JobSkill, "job_id")
    )
    known = {} if known is None else known
    ids = lookup_skills(db, row.skills, known)
    db.execute(delete(cls).where(getattr(cls, field) == row.id))
    db.add_all([cls(**{field: row.id, "skill_id": id}) for id in ids])


def bootstrap(db):
    if db.scalar(select(Occupation.id).limit(1)):
        return
    known = dict(db.execute(select(Skill.key, Skill.id)).all())
    for title, mission, raw in CATALOG:
        db.add(Occupation(title=title, description=mission))
        lookup_skills(db, raw.split("|"), known)
    for cls in [Candidate, Job]:
        for row in db.scalars(select(cls)):
            sync_skills(db, row, known)
    db.commit()
