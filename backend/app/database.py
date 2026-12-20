import os
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    event,
)
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()
url = os.getenv("DATABASE_URL", "sqlite:///driss.db")
engine = create_engine(
    url,
    connect_args={"check_same_thread": False} if url.startswith("sqlite") else {},
    pool_pre_ping=True,
)
if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def configure_sqlite(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=15000")


Session = sessionmaker(bind=engine, expire_on_commit=False)


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Company(Base):
    __tablename__ = "companies"
    id = Column(Integer, primary_key=True)
    name = Column(String(130), unique=True, nullable=False)


class Candidate(Base):
    __tablename__ = "candidates"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
    title = Column(String(160), default="")
    city = Column(String(80), default="")
    skills = Column(JSON, default=list)
    languages = Column(JSON, default=list)
    experience = Column(Integer)
    education = Column(Integer)
    description = Column(Text, default="")


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String(200), unique=True, nullable=False)
    password = Column(String(256), nullable=False)
    name = Column(String(120), nullable=False)
    role = Column(String(20), nullable=False)
    candidate_id = Column(ForeignKey("candidates.id"), unique=True)
    company_id = Column(ForeignKey("companies.id"))


class Token(Base):
    __tablename__ = "sessions"
    digest = Column(String(64), primary_key=True)
    user_id = Column(ForeignKey("users.id"), nullable=False)
    expires = Column(DateTime, nullable=False)


class Job(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True)
    company_id = Column(ForeignKey("companies.id"), nullable=False, index=True)
    title = Column(String(160), nullable=False)
    city = Column(String(80), nullable=False)
    skills = Column(JSON, default=list)
    preferred_skills = Column(JSON, default=list)
    deadline = Column(DateTime)
    languages = Column(JSON, default=list)
    experience = Column(Integer)
    education = Column(Integer)
    description = Column(Text, nullable=False)
    contract = Column(String(30), default="CDI")
    status = Column(String(30), default="Ouverte")
    created = Column(DateTime, default=now)


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (UniqueConstraint("candidate_id", "job_id"),)
    id = Column(Integer, primary_key=True)
    candidate_id = Column(ForeignKey("candidates.id"), nullable=False, index=True)
    job_id = Column(ForeignKey("jobs.id"), nullable=False, index=True)
    status = Column(String(40), default="À examiner")
    updated = Column(DateTime, default=now, index=True)


class ApplicationEvent(Base):
    __tablename__ = "application_events"
    id = Column(Integer, primary_key=True)
    application_id = Column(ForeignKey("applications.id"), nullable=False, index=True)
    status = Column(String(40), nullable=False)
    recorded = Column(DateTime, default=now, nullable=False)
    appointment = Column(DateTime)
    location = Column(String(240))


class Match(Base):
    __tablename__ = "matches"
    id = Column(Integer, primary_key=True)
    fingerprint = Column(String(64), unique=True)
    candidate_id = Column(ForeignKey("candidates.id"), nullable=False)
    job_id = Column(ForeignKey("jobs.id"), nullable=False)
    detail = Column(JSON, nullable=False)
    created = Column(DateTime, default=now)


class Feedback(Base):
    __tablename__ = "feedback"
    id = Column(Integer, primary_key=True)
    match_id = Column(ForeignKey("matches.id"), nullable=False)
    user_id = Column(ForeignKey("users.id"), nullable=False)
    decision = Column(String(40), nullable=False)
    created = Column(DateTime, default=now)


class Audit(Base):
    __tablename__ = "audit"
    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("users.id"))
    action = Column(String(200), nullable=False)
    created = Column(DateTime, default=now)


class Config(Base):
    __tablename__ = "configurations"
    id = Column(Integer, primary_key=True)
    weights = Column(JSON, nullable=False)


class Saved(Base):
    __tablename__ = "saved_jobs"
    candidate_id = Column(ForeignKey("candidates.id"), primary_key=True)
    job_id = Column(ForeignKey("jobs.id"), primary_key=True)


class PipelineRun(Base):
    __tablename__ = "pipeline_runs"
    id = Column(Integer, primary_key=True)
    started = Column(DateTime, nullable=False)
    finished = Column(DateTime)
    state = Column(String(30), nullable=False)
    report = Column(JSON)


class Imported(Base):
    __tablename__ = "imported_profiles"
    source_id = Column(String(100), primary_key=True)
    candidate_id = Column(ForeignKey("candidates.id"), nullable=False, unique=True)


class UpdateEvent(Base):
    __tablename__ = "update_events"
    id = Column(Integer, primary_key=True)
    kind = Column(String(20), nullable=False)
    item_id = Column(Integer, nullable=False)
    status = Column(String(20), nullable=False, index=True)
    attempts = Column(Integer, default=0)
    error = Column(String(100))
    finished = Column(DateTime)
