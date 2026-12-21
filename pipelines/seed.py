import os
from datetime import timedelta

import numpy as np
from sqlalchemy import select

from ai.matching.engine import WEIGHTS
from backend.app.career import CareerEntry, EmployerDetails
from backend.app.database import Application, Candidate, Company, Config, Job, User, now
from backend.app.security import hash_password
from data.references.occupations import CATALOG, CITIES

FIRST = (
    "Salma Yassine Imane Amine Sara Mehdi Ghita Othmane Lina Anas Meryem "
    "Hamza Amina Idriss Nisrine Rania Hiba Najib"
).split()
LAST = (
    "Bennani El-Mansouri Alaoui Berrada El-Idrissi Chraïbi Amrani Tazi "
    "Benali Akesbi Lahlou Bennis Belkadi El-Fassi Naciri"
).split()
STATUS = ["À examiner", "En étude", "Entretien prévu", "Retenue", "Clôturée"]


def seed(db, full=False):
    if db.scalar(select(User.id).limit(1)):
        return
    # Le jeu de démonstration reste reproductible, y compris les profils incomplets.
    rng = np.random.default_rng(132026)

    def pick(values):
        return values[int(rng.integers(len(values)))]

    def skills(raw, maximum):
        size = int(rng.integers(3, maximum + 1))
        return rng.choice(raw.split("|"), size=size, replace=False).tolist()

    nc, nj, nco = (1000, 300, 50) if full else (90, 32, 12)
    prefix = [
        "Atlas",
        "Ocre",
        "Rif",
        "Noria",
        "Sillage",
        "Argan",
        "Amane",
        "Safran",
        "Tissa",
        "Zellige",
    ]
    suffix = ["Services", "Industries", "Distribution", "Solutions", "Conseil"]
    companies = [
        Company(name=prefix[i % 10] + " " + suffix[(i + i // 10) % 5])
        for i in range(nco)
    ]
    db.add_all(companies)
    db.flush()
    for i, company in enumerate(companies):
        if i % 6 != 5:
            db.add(
                EmployerDetails(
                    company_id=company.id,
                    city=CITIES[i % len(CITIES)],
                    sector=[
                        "Services aux entreprises",
                        "Industrie",
                        "Distribution",
                        "Conseil",
                    ][(i // 3) % 4],
                    activity="",
                )
            )
    candidates = []
    for i in range(nc):
        title, mission, raw = CATALOG[i % len(CATALOG)]
        candidates.append(
            Candidate(
                name=pick(FIRST) + " " + pick(LAST),
                title=title,
                description=mission.split(",")[0] if i % 3 else "",
                skills=skills(raw, 9) if i % 13 else [],
                city=pick(CITIES[:8] if i % 3 else CITIES),
                experience=pick([0, 6, 12, 24, 36, 48, 72, None]),
                education=pick([2, 3, 5, None]),
                languages=pick(
                    [["Français", "Arabe"], ["Français", "Anglais"], ["Arabe"], []]
                ),
            )
        )
    db.add_all(candidates)
    jobs = []
    for i in range(nj):
        title, mission, raw = CATALOG[i % len(CATALOG)]
        jobs.append(
            Job(
                company_id=companies[i % nco].id,
                title=title,
                description=mission,
                skills=skills(raw, 6),
                city=pick(CITIES),
                experience=pick([6, 12, 24, 36]),
                education=pick([2, 3, 5]),
                languages=pick([["Français"], ["Arabe", "Français"], ["Anglais"]]),
                contract=pick(["CDI", "CDI", "CDD", "Insertion"]),
                status="Clôturée" if i % 12 == 11 else "Ouverte",
                created=now() - timedelta(days=int(rng.integers(1, 61))),
            )
        )
    db.add_all(jobs)
    db.flush()
    from datetime import date

    for i, c in enumerate(candidates):
        if c.experience and i % 4:
            end = date(2026, 9, 1)
            start = end - timedelta(days=round(c.experience * 30.4))
            db.add(
                CareerEntry(
                    candidate_id=c.id,
                    kind="Expérience",
                    title=c.title,
                    organization=companies[(i + 3) % nco].name,
                    started=start,
                    ended=end,
                )
            )
        if c.education and i % 3:
            db.add(
                CareerEntry(
                    candidate_id=c.id,
                    kind="Diplôme",
                    title=f"Formation professionnelle · Bac +{c.education}",
                    organization="Institut de formation de " + c.city,
                    started=date(2017, 9, 1),
                    ended=date(2017 + c.education, 6, 30),
                )
            )
    pairs = set()
    for i, c in enumerate(candidates):
        for j in [
            pick([k for k in range(nj) if k % len(CATALOG) == i % len(CATALOG)]),
            int(rng.integers(nj)),
        ]:
            if (i, j) in pairs:
                continue
            pairs.add((i, j))
            db.add(
                Application(
                    candidate_id=c.id,
                    job_id=jobs[j].id,
                    status=str(rng.choice(STATUS, p=np.array([5, 3, 2, 1, 1]) / 12)),
                    updated=max(
                        jobs[j].created,
                        now() - timedelta(hours=int(rng.integers(1, 720))),
                    ),
                )
            )
    pwd = hash_password(os.getenv("DEMO_PASSWORD", "Atelier-Driss-26"))
    for role, name in [
        ("advisor", "Leïla Amrani"),
        ("employer", "Nabil Tazi"),
        ("candidate", candidates[1].name),
        ("admin", "Administration locale"),
    ]:
        db.add(
            User(
                name=name,
                role=role,
                email=role + "@demo.local",
                password=pwd,
                candidate_id=candidates[1].id if role == "candidate" else None,
                company_id=companies[0].id if role == "employer" else None,
            )
        )
    if full:
        for i in range(19):
            db.add(
                User(
                    name=pick(FIRST) + " " + pick(LAST),
                    role="advisor",
                    email=f"advisor{i+2}@demo.local",
                    password=pwd,
                )
            )
    db.add(Config(weights=WEIGHTS))
    db.commit()
