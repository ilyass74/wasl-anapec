import csv
import hashlib
import io
import json
import os
import secrets
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from datetime import time as daytime
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Cookie,
    Depends,
    FastAPI,
    File,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
)
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from pypdf import PdfReader
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from ai.matching.engine import VERSION, WEIGHTS, score
from ai.preprocessing.profile import experience_months, skills_in
from backend.app.database import (
    Application,
    ApplicationEvent,
    Audit,
    Candidate,
    Company,
    Config,
    Feedback,
    Job,
    Match,
    Saved,
    Session,
    Token,
    User,
    now,
)
from backend.app.security import digest, hash_password, verify
from backend.migrations.runner import migrate
from pipelines.seed import STATUS, seed

from .access import routes as access_routes
from .career import career_routes
from .catalog import bootstrap, sync_skills
from .events import consume, enqueue
from .observability import install
from .operations import REGIONS, register_operations
from .orientation import router as orientation_router
from .shortlists import routes as shortlist_routes

ROOT = Path(__file__).resolve().parents[2]


@asynccontextmanager
async def lifespan(app):
    if os.getenv("WEBSITE_SITE_NAME"):
        if not os.getenv("DATABASE_URL", "").startswith("postgresql+psycopg://"):
            raise RuntimeError("Azure nécessite une base PostgreSQL persistante.")
        if (
            os.getenv("COOKIE_SECURE") != "1"
            or len(os.getenv("DEMO_PASSWORD", "")) < 20
        ):
            raise RuntimeError(
                "Configurez COOKIE_SECURE et un secret de démonstration."
            )

    from ai.embeddings.local import ENABLED, embed

    if ENABLED:
        embed("Emploi")
    migrate()
    with Session() as db:
        seed(db, os.getenv("DATASET_SIZE") == "full")
        bootstrap(db)
    yield


app = FastAPI(title="WASL · API de recrutement", version="1.0", lifespan=lifespan)
api = APIRouter(prefix="/api/v1")


def database():
    with Session() as db:
        yield db


DB = Depends(database)


def require_user(driss_session: str = Cookie(default=""), db=DB):
    token = db.get(Token, digest(driss_session))
    if not token or token.expires < now():
        raise HTTPException(401, "Votre session a expiré. Reconnectez-vous.")
    return db.get(User, token.user_id)


AUTH = Depends(require_user)


def role(user, *allowed):
    if user.role not in allowed:
        raise HTTPException(403, "Cette action est réservée à un autre espace.")


def record(db, model, id):
    item = db.get(model, id)
    if item is None:
        raise HTTPException(404, "Ce dossier est introuvable.")
    return item


def public(item):
    return {c.name: getattr(item, c.name) for c in item.__table__.columns}


def actor(u):
    return {
        k: getattr(u, k) for k in ["id", "name", "role", "candidate_id", "company_id"]
    }


def commit(db, u, action):
    db.add(Audit(user_id=u.id, action=action))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Cet enregistrement existe déjà.")


def job_access(u, j):
    if u.role == "employer" and u.company_id != j.company_id:
        raise HTTPException(403, "Cette offre relève d’un autre employeur.")


def candidate_access(u, c):
    if u.role == "candidate" and u.candidate_id != c.id:
        raise HTTPException(403, "Ce dossier est privé.")


def job_data(db, j):
    values = public(j)
    if j.deadline and j.deadline < now():
        values["status"] = "Clôturée"
    return dict(**values, company=db.get(Company, j.company_id).name)


def describe(db, a):
    c = db.get(Candidate, a.candidate_id)
    j = db.get(Job, a.job_id)
    return dict(
        **public(a),
        name=c.name,
        title=j.title,
        city=j.city,
        company=db.get(Company, j.company_id).name,
    )


def scope(stmt, u):
    if u.role == "candidate":
        return stmt.where(Application.candidate_id == u.candidate_id)
    if u.role == "employer":
        return stmt.where(
            Application.job_id.in_(select(Job.id).where(Job.company_id == u.company_id))
        )
    return stmt


class Login(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=1, max_length=200)


class Register(Login):
    name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=10, max_length=200)


class Profile(BaseModel):
    title: str = Field(default="", max_length=160)
    city: str = Field(default="", max_length=80)
    experience: int | None = Field(default=None, ge=0, le=720)
    education: int | None = Field(default=None, ge=0, le=12)
    skills: list[str] = Field(default_factory=list, max_length=100)
    languages: list[str] = Field(default_factory=list, max_length=25)
    description: str = Field(default="", max_length=5000)

    @field_validator("skills", "languages")
    @classmethod
    def clean(cls, items):
        if any(len(s) > 100 for s in items):
            raise ValueError("Libellé trop long")
        return list(dict.fromkeys(x.strip() for x in items if x.strip()))


class Offer(Profile):
    title: str = Field(min_length=3, max_length=160)
    city: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=12, max_length=5000)
    preferred_skills: list[str] = Field(default_factory=list, max_length=100)
    deadline: date | None = None
    contract: Literal["CDI", "CDD", "Insertion", "Stage"] = "CDI"
    status: Literal["Ouverte", "Clôturée"] = "Ouverte"


class Pair(BaseModel):
    candidate_id: int
    job_id: int


class Decision(BaseModel):
    decision: Literal["À proposer", "À approfondir", "Écarté après examen"]


class Stage(BaseModel):
    status: str
    expected_updated: datetime | None = None
    appointment: datetime | None = None
    location: str = Field(default="", max_length=240)


def appointment_time(local):
    if local.tzinfo is not None:
        raise HTTPException(422, "Saisissez l’heure locale du Maroc.")
    zone = ZoneInfo("Africa/Casablanca")
    utc = local.replace(tzinfo=zone).astimezone(timezone.utc)
    if (
        utc.astimezone(zone).replace(tzinfo=None) != local
        or local.replace(tzinfo=zone, fold=1).utcoffset()
        != local.replace(tzinfo=zone).utcoffset()
    ):
        raise HTTPException(
            422,
            "Cette heure correspond à un changement d’heure au Maroc. "
            "Choisissez un autre créneau.",
        )
    return utc.replace(tzinfo=None)


def upcoming(db, u):
    latest = select(func.max(ApplicationEvent.id)).group_by(
        ApplicationEvent.application_id
    )
    stmt = (
        scope(select(Application, ApplicationEvent), u)
        .join(ApplicationEvent, ApplicationEvent.application_id == Application.id)
        .where(
            ApplicationEvent.id.in_(latest),
            ApplicationEvent.appointment >= now(),
            Application.status == "Entretien prévu",
        )
        .order_by(ApplicationEvent.appointment)
        .limit(5)
    )
    return [
        dict(**describe(db, a), appointment=e.appointment, location=e.location)
        for a, e in db.execute(stmt)
    ]


def dossier(db, a):
    events = list(
        db.scalars(
            select(ApplicationEvent)
            .where(ApplicationEvent.application_id == a.id)
            .order_by(ApplicationEvent.id.desc())
        )
    )
    latest = events[0] if events else None
    return dict(
        **describe(db, a),
        appointment=latest.appointment if latest else None,
        location=latest.location if latest else None,
        history=[
            {"status": e.status, "recorded": e.recorded, "appointment": e.appointment}
            for e in events
        ],
    )


class Weights(BaseModel):
    weights: dict[str, int]


attempts = defaultdict(deque)


def throttle(request):
    key = request.client.host if request.client else "local"
    q = attempts[key]
    while q and q[0] < time.monotonic() - 60:
        q.popleft()
    if len(q) >= 40:
        raise HTTPException(429, "Trop de tentatives. Réessayez dans une minute.")
    q.append(time.monotonic())


def session_for(u, db, response):
    raw = secrets.token_urlsafe(32)
    db.add(Token(user_id=u.id, digest=digest(raw), expires=now() + timedelta(hours=8)))
    commit(db, u, "Ouverture de session")
    response.set_cookie(
        "driss_session",
        raw,
        max_age=28800,
        httponly=True,
        samesite="strict",
        secure=os.getenv("COOKIE_SECURE") == "1",
    )
    return actor(u)


@api.post("/auth/login")
def login(body: Login, request: Request, response: Response, db=DB):
    throttle(request)
    u = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if not u or not verify(body.password, u.password):
        raise HTTPException(401, "Adresse ou mot de passe incorrect.")
    return session_for(u, db, response)


@api.post("/auth/register")
def register(body: Register, request: Request, response: Response, db=DB):
    throttle(request)
    email = body.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(422, "Adresse électronique invalide.")
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(409, "Adresse déjà utilisée.")
    c = Candidate(name=body.name.strip())
    db.add(c)
    db.flush()
    u = User(
        name=c.name,
        email=email,
        password=hash_password(body.password),
        role="candidate",
        candidate_id=c.id,
    )
    db.add(u)
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "Adresse déjà utilisée.")
    return session_for(u, db, response)


@api.get("/auth/me")
def me(u=AUTH):
    return actor(u)


@api.post("/auth/logout")
def logout(response: Response, driss_session: str = Cookie(default=""), u=AUTH, db=DB):
    db.delete(db.get(Token, digest(driss_session)))
    db.commit()
    response.delete_cookie("driss_session")


def open_offer():
    return (Job.status == "Ouverte") & (
        Job.deadline.is_(None) | (Job.deadline >= now())
    )


@api.get("/analytics/overview")
def overview(u=AUTH, db=DB):
    stmt = scope(select(Application), u)
    sub = stmt.subquery()
    statuses = dict(
        db.execute(select(sub.c.status, func.count()).group_by(sub.c.status)).all()
    )
    jobs = select(func.count(Job.id)).where(open_offer())
    if u.role == "employer":
        jobs = jobs.where(Job.company_id == u.company_id)
    return dict(
        upcoming=upcoming(db, u),
        total=sum(statuses.values()),
        statuses=statuses,
        jobs=db.scalar(jobs),
        recent=[
            describe(db, a)
            for a in db.scalars(
                stmt.order_by(Application.updated.desc(), Application.id.desc()).limit(
                    6
                )
            )
        ],
    )


def application_query(u, status, q, city, region, job_id=None):
    stmt = scope(
        select(Application)
        .join(Job, Job.id == Application.job_id)
        .join(Candidate, Candidate.id == Application.candidate_id),
        u,
    )
    if job_id is not None:
        stmt = stmt.where(Application.job_id == job_id)
    if status:
        stmt = stmt.where(Application.status == status)
    if city:
        stmt = stmt.where(Job.city == city)
    if region:
        stmt = stmt.where(Job.city.in_([c for c, r in REGIONS.items() if r == region]))
    if q:
        stmt = stmt.where(Job.title.ilike(f"%{q}%") | Candidate.name.ilike(f"%{q}%"))
    return stmt


@api.get("/applications")
def applications(
    job_id: int | None = None,
    status: str = "",
    q: str = "",
    city: str = "",
    region: str = "",
    offset: int = Query(0, ge=0),
    limit: int = Query(25, ge=1, le=100),
    u=AUTH,
    db=DB,
):
    stmt = application_query(u, status, q, city, region, job_id)
    base = application_query(u, "", q, city, region, job_id).subquery()
    counts = dict(
        db.execute(select(base.c.status, func.count()).group_by(base.c.status)).all()
    )
    return dict(
        counts=counts,
        total=db.scalar(select(func.count()).select_from(stmt.subquery())),
        items=[
            describe(db, a)
            for a in db.scalars(
                stmt.order_by(Application.updated.desc(), Application.id.desc())
                .offset(offset)
                .limit(limit)
            )
        ],
    )


@api.get("/applications/{id}")
def application(id: int, u=AUTH, db=DB):
    a = db.scalar(scope(select(Application).where(Application.id == id), u))
    if not a:
        raise HTTPException(404, "Candidature introuvable.")
    return dossier(db, a)


@api.patch("/applications/{id}")
def stage(id: int, body: Stage, u=AUTH, db=DB):
    role(u, "employer", "advisor")
    a = db.scalar(
        scope(select(Application).where(Application.id == id), u).with_for_update()
    )
    if not a:
        raise HTTPException(404, "Candidature introuvable.")
    if body.expected_updated is not None and body.expected_updated != a.updated:
        raise HTTPException(
            409, "Ce dossier vient d’être modifié. Rechargez-le avant de poursuivre."
        )
    if body.status not in STATUS:
        raise HTTPException(422, "Statut inconnu.")
    place = body.location.strip()
    if bool(place) != bool(body.appointment) or (
        place and body.status != "Entretien prévu"
    ):
        raise HTTPException(
            422, "Indiquez la date, l’heure et les modalités de l’entretien."
        )
    at = appointment_time(body.appointment) if body.appointment else None
    if at and at <= now():
        raise HTTPException(422, "Choisissez une date d’entretien à venir.")
    last = db.scalar(
        select(ApplicationEvent)
        .where(ApplicationEvent.application_id == id)
        .order_by(ApplicationEvent.id.desc())
        .limit(1)
    )
    if (
        a.status == body.status
        and (last.appointment if last else None) == at
        and (last.location if last else None) == (place or None)
    ):
        return dossier(db, a)
    if not last:
        db.add(ApplicationEvent(application_id=id, status=a.status, recorded=a.updated))
    a.status = body.status
    a.updated = now()
    db.add(
        ApplicationEvent(
            application_id=id,
            status=a.status,
            recorded=a.updated,
            appointment=at,
            location=place or None,
        )
    )
    commit(db, u, f"Candidature {id} · {body.status}")
    return dossier(db, a)


@api.get("/jobs")
def jobs(
    status: str = "",
    q: str = "",
    city: str = "",
    region: str = "",
    offset: int = Query(0, ge=0),
    limit: int = Query(25, ge=1, le=100),
    saved: bool = False,
    u=AUTH,
    db=DB,
):
    stmt = select(Job)
    if u.role == "employer":
        stmt = stmt.where(Job.company_id == u.company_id)
    if u.role == "candidate":
        stmt = stmt.where(open_offer())
    if status:
        stmt = stmt.where(open_offer() if status == "Ouverte" else Job.status == status)
    if saved:
        stmt = stmt.where(
            Job.id.in_(select(Saved.job_id).where(Saved.candidate_id == u.candidate_id))
        )
    if q:
        stmt = stmt.where(Job.title.ilike(f"%{q}%"))
    if city:
        stmt = stmt.where(Job.city == city)
    if region:
        stmt = stmt.where(Job.city.in_([c for c, r in REGIONS.items() if r == region]))
    items = [
        job_data(db, j)
        for j in db.scalars(stmt.order_by(Job.id.desc()).offset(offset).limit(limit))
    ]
    if u.role != "candidate" and items:
        totals = dict(
            db.execute(
                select(Application.job_id, func.count())
                .where(Application.job_id.in_([j["id"] for j in items]))
                .group_by(Application.job_id)
            ).all()
        )
        for item in items:
            item["applications"] = totals.get(item["id"], 0)
    return dict(
        total=db.scalar(select(func.count()).select_from(stmt.subquery())), items=items
    )


@api.get("/jobs/{id}")
def job(id: int, u=AUTH, db=DB):
    j = record(db, Job, id)
    job_access(u, j)
    return dict(
        **job_data(db, j),
        application_id=(
            db.scalar(
                select(Application.id).where(
                    Application.candidate_id == u.candidate_id, Application.job_id == id
                )
            )
            if u.role == "candidate"
            else None
        ),
        saved=bool(u.candidate_id and db.get(Saved, (u.candidate_id, id))),
    )


def offer_values(body):
    values = body.model_dump()
    values["deadline"] = (
        datetime.combine(body.deadline, daytime.max) if body.deadline else None
    )
    if values["deadline"] and values["deadline"] < now() and body.status == "Ouverte":
        raise HTTPException(422, "La date limite est passée.")
    if any(len(x) > 100 for x in body.preferred_skills):
        raise HTTPException(422, "Libellé de compétence trop long.")
    return values


@api.post("/jobs")
def create_job(body: Offer, tasks: BackgroundTasks, u=AUTH, db=DB):
    role(u, "employer")
    j = Job(company_id=u.company_id, **offer_values(body))
    db.add(j)
    db.flush()
    sync_skills(db, j)
    event = enqueue(db, "job", j.id)
    commit(db, u, "Publication d’une offre")
    tasks.add_task(consume, event.id)
    return job_data(db, j)


@api.put("/jobs/{id}")
def edit_job(id: int, body: Offer, tasks: BackgroundTasks, u=AUTH, db=DB):
    role(u, "employer", "advisor")
    j = record(db, Job, id)
    job_access(u, j)
    for k, v in offer_values(body).items():
        setattr(j, k, v)
    sync_skills(db, j)
    event = enqueue(db, "job", id)
    commit(db, u, f"Modification de l’offre {id}")
    tasks.add_task(consume, event.id)
    return job_data(db, j)


@api.post("/jobs/{id}/apply")
def apply(id: int, u=AUTH, db=DB):
    role(u, "candidate")
    j = record(db, Job, id)
    if j.status != "Ouverte" or (j.deadline and j.deadline < now()):
        raise HTTPException(409, "Cette offre est clôturée.")
    a = Application(job_id=id, candidate_id=u.candidate_id)
    db.add(a)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Vous avez déjà postulé à cette offre.")
    db.add(ApplicationEvent(application_id=a.id, status=a.status, recorded=a.updated))
    commit(db, u, f"Candidature à l’offre {id}")
    return describe(db, a)


@api.post("/jobs/{id}/save")
def save(id: int, u=AUTH, db=DB):
    role(u, "candidate")
    record(db, Job, id)
    s = db.get(Saved, (u.candidate_id, id))
    if s:
        db.delete(s)
    else:
        db.add(Saved(candidate_id=u.candidate_id, job_id=id))
    commit(db, u, "Mise à jour des offres sauvegardées")
    return {"saved": not bool(s)}


@api.get("/candidates")
def candidates(
    q: str = "",
    city: str = "",
    region: str = "",
    offset: int = Query(0, ge=0),
    limit: int = Query(25, ge=1, le=100),
    u=AUTH,
    db=DB,
):
    role(u, "advisor", "admin")
    stmt = select(Candidate)
    if q:
        stmt = stmt.where(
            Candidate.name.ilike(f"%{q}%") | Candidate.title.ilike(f"%{q}%")
        )
    if city:
        stmt = stmt.where(Candidate.city == city)
    if region:
        stmt = stmt.where(
            Candidate.city.in_([c for c, r in REGIONS.items() if r == region])
        )
    return dict(
        total=db.scalar(select(func.count()).select_from(stmt.subquery())),
        items=[
            public(c)
            for c in db.scalars(
                stmt.order_by(Candidate.name, Candidate.id).offset(offset).limit(limit)
            )
        ],
    )


@api.get("/candidates/{id}")
def candidate(id: int, u=AUTH, db=DB):
    role(u, "candidate", "advisor", "admin")
    c = record(db, Candidate, id)
    candidate_access(u, c)
    return public(c)


@api.put("/candidates/{id}")
def edit_profile(id: int, body: Profile, tasks: BackgroundTasks, u=AUTH, db=DB):
    role(u, "candidate", "advisor")
    c = record(db, Candidate, id)
    candidate_access(u, c)
    for k, v in body.model_dump().items():
        setattr(c, k, v)
    sync_skills(db, c)
    event = enqueue(db, "candidate", id)
    commit(db, u, f"Actualisation du profil {id}")
    tasks.add_task(consume, event.id)
    return public(c)


@api.post("/cv/extract")
async def extract(file: UploadFile = File(...), u=AUTH):
    role(u, "candidate")
    data = await file.read(2_000_001)
    if len(data) > 2_000_000 or not data.startswith(b"%PDF-"):
        raise HTTPException(422, "Choisissez un PDF texte de moins de 2 Mo.")
    try:
        reader = PdfReader(io.BytesIO(data))
        if len(reader.pages) > 10:
            raise ValueError()
        text = "\n".join(p.extract_text() or "" for p in reader.pages)[:5000]
    except Exception:
        raise HTTPException(422, "Le PDF est illisible, protégé ou dépasse dix pages.")
    if not text.strip():
        raise HTTPException(422, "Ce PDF ne contient aucun texte sélectionnable.")
    return {
        "text": text,
        "skills": skills_in(text),
        "experience": experience_months(text),
    }


def config(db):
    return db.scalar(select(Config).order_by(Config.id.desc()).limit(1))


def pair_access(u, c, j):
    candidate_access(u, c)
    job_access(u, j)


def match_for(db, c, j, cfg):
    result = score(c, j, cfg.weights, cfg.id)
    fingerprint = hashlib.sha256(
        json.dumps([c.id, j.id, result], sort_keys=True).encode()
    ).hexdigest()
    m = db.scalar(select(Match).where(Match.fingerprint == fingerprint))
    if not m:
        try:
            with db.begin_nested():
                m = Match(
                    candidate_id=c.id,
                    job_id=j.id,
                    detail=result,
                    fingerprint=fingerprint,
                )
                db.add(m)
                db.flush()
        except IntegrityError:
            m = db.scalar(select(Match).where(Match.fingerprint == fingerprint))
    return m


@api.post("/matching/compute")
def compute(body: Pair, u=AUTH, db=DB):
    c = record(db, Candidate, body.candidate_id)
    j = record(db, Job, body.job_id)
    pair_access(u, c, j)
    m = match_for(db, c, j, config(db))
    db.commit()
    return dict(id=m.id, name=c.name, title=j.title, **m.detail)


@api.get("/matching/{id}/explanation")
def explanation(id: int, u=AUTH, db=DB):
    m = record(db, Match, id)
    c = record(db, Candidate, m.candidate_id)
    j = record(db, Job, m.job_id)
    pair_access(u, c, j)
    return dict(id=m.id, name=c.name, title=j.title, **m.detail)


@api.post("/matching/{id}/feedback")
def feedback(id: int, body: Decision, u=AUTH, db=DB):
    role(u, "advisor", "employer")
    m = record(db, Match, id)
    job_access(u, record(db, Job, m.job_id))
    db.add(Feedback(match_id=id, user_id=u.id, decision=body.decision))
    commit(db, u, f"Rapprochement {id} · {body.decision}")
    return body


def ranked(db, c, j, offset, limit):
    cfg = config(db)
    rows = []
    for item in db.scalars(select(Candidate) if j else select(Job).where(open_offer())):
        detail = score(item if j else c, j or item, cfg.weights, cfg.id)
        rows.append(
            dict(
                id=item.id,
                label=item.name if j else item.title,
                city=item.city,
                score=detail["score"],
                coverage=detail["coverage"],
            )
        )
    rows.sort(
        key=lambda x: (
            -(x["score"] if x["score"] is not None else -1),
            -x["coverage"],
            x["id"],
        )
    )
    return dict(total=len(rows), items=rows[offset : offset + limit])


@api.get("/jobs/{id}/candidates")
def job_candidates(
    id: int,
    offset: int = Query(0, ge=0),
    limit: int = Query(25, ge=1, le=100),
    u=AUTH,
    db=DB,
):
    role(u, "employer", "advisor", "admin")
    j = record(db, Job, id)
    job_access(u, j)
    return ranked(db, None, j, offset, limit)


@api.get("/candidates/{id}/recommendations")
def recommendations(
    id: int,
    offset: int = Query(0, ge=0),
    limit: int = Query(25, ge=1, le=100),
    u=AUTH,
    db=DB,
):
    role(u, "candidate", "advisor", "admin")
    c = record(db, Candidate, id)
    candidate_access(u, c)
    return ranked(db, c, None, offset, limit)


@api.get("/companies")
def companies(u=AUTH, db=DB):
    role(u, "advisor", "admin", "employer")
    stmt = select(Company)
    if u.role == "employer":
        stmt = stmt.where(Company.id == u.company_id)
    return [
        dict(
            **public(c),
            jobs=db.scalar(select(func.count(Job.id)).where(Job.company_id == c.id)),
        )
        for c in db.scalars(stmt.order_by(Company.name))
    ]


@api.get("/admin/config")
def settings(u=AUTH, db=DB):
    role(u, "admin")
    return public(config(db))


@api.post("/admin/config")
def settings_update(body: Weights, u=AUTH, db=DB):
    role(u, "admin")
    w = body.weights
    if set(w) != set(WEIGHTS) or min(w.values()) < 0 or sum(w.values()) != 100:
        raise HTTPException(422, "Les six pondérations doivent totaliser 100 %.")
    cfg = Config(weights=w)
    db.add(cfg)
    commit(db, u, "Nouvelle pondération")
    return public(cfg)


@api.get("/audit")
def audit(u=AUTH, db=DB):
    role(u, "admin", "advisor")
    stmt = select(Audit).order_by(Audit.id.desc()).limit(100)
    if u.role == "advisor":
        stmt = stmt.where(Audit.user_id == u.id)
    return [public(a) for a in db.scalars(stmt)]


@api.get("/report.csv")
def export(
    job_id: int | None = None,
    status: str = "",
    q: str = "",
    city: str = "",
    region: str = "",
    u=AUTH,
    db=DB,
):
    role(u, "employer", "advisor", "admin")
    out = io.StringIO()
    w = csv.writer(out, delimiter=";")
    w.writerow(["Dossier", "Poste", "Ville", "Statut", "Mise à jour"])
    for a in db.scalars(
        application_query(u, status, q, city, region, job_id).order_by(
            Application.updated.desc(), Application.id.desc()
        )
    ):
        r = describe(db, a)
        w.writerow(
            [
                (
                    "'" + str(v)
                    if str(v).startswith(("=", "+", "-", "@", "\t", "\r"))
                    else v
                )
                for v in (r["id"], r["title"], r["city"], r["status"], r["updated"])
            ]
        )
    return Response(
        "\ufeff" + out.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=suivi-candidatures.csv"},
    )


@api.get("/health")
def health(db=DB):
    db.execute(select(1))
    return {"database": "disponible", "model": VERSION}


access_routes(api, AUTH, DB, role, record, commit, actor)
shortlist_routes(api, AUTH, DB, role, record, job_access, commit)
career_routes(api, AUTH, DB, role, record, candidate_access, commit, public)
register_operations(api, AUTH, DB, role, config, job_access, record)
install(app)
app.include_router(api)
app.include_router(orientation_router)
app.mount("/assets", StaticFiles(directory=ROOT / "frontend"), name="assets")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(ROOT / "frontend/index.html")
