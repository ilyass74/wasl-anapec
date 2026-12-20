from datetime import date
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import Date, select

from .database import (
    Base,
    Candidate,
    Column,
    Company,
    ForeignKey,
    Integer,
    String,
    Text,
)


class CareerEntry(Base):
    __tablename__ = "career_entries"
    id = Column(Integer, primary_key=True)
    candidate_id = Column(ForeignKey("candidates.id"), nullable=False, index=True)
    kind = Column(String(30), nullable=False)
    title = Column(String(160), nullable=False)
    organization = Column(String(160), nullable=False)
    started = Column(Date, nullable=False)
    ended = Column(Date)


class EmployerDetails(Base):
    __tablename__ = "employer_details"
    company_id = Column(ForeignKey("companies.id"), primary_key=True)
    city = Column(String(80), default="")
    sector = Column(String(100), default="")
    activity = Column(Text, default="")


class Entry(BaseModel):
    kind: Literal["Expérience", "Diplôme", "Certification"]
    title: str = Field(min_length=2, max_length=160)
    organization: str = Field(min_length=2, max_length=160)
    started: date
    ended: date | None = None

    @model_validator(mode="after")
    def chronology(self):
        if self.ended and self.ended < self.started:
            raise ValueError("La fin précède le début.")
        return self


class CompanyForm(BaseModel):
    city: str = Field(max_length=80)
    sector: str = Field(max_length=100)
    activity: str = Field(max_length=3000)


def career_routes(
    api, auth, dependency, role, record, candidate_access, commit, public
):
    def check(u, db, id):
        role(u, "candidate", "advisor", "admin")
        candidate_access(u, record(db, Candidate, id))

    @api.get("/candidates/{id}/career")
    def career(id: int, u=auth, db=dependency):
        check(u, db, id)
        return [
            public(e)
            for e in db.scalars(
                select(CareerEntry)
                .where(CareerEntry.candidate_id == id)
                .order_by(CareerEntry.started.desc())
            )
        ]

    @api.post("/candidates/{id}/career")
    def add(id: int, body: Entry, u=auth, db=dependency):
        role(u, "candidate", "advisor")
        check(u, db, id)
        entry = CareerEntry(candidate_id=id, **body.model_dump())
        db.add(entry)
        commit(db, u, f"Ajout au parcours {id}")
        return public(entry)

    @api.get("/companies/{id}")
    def company(id: int, u=auth, db=dependency):
        role(u, "advisor", "admin", "employer")
        if u.role == "employer" and id != u.company_id:
            raise HTTPException(403, "Cette fiche relève d’un autre employeur.")
        c = record(db, Company, id)
        info = db.get(EmployerDetails, id)
        return {
            "id": id,
            "name": c.name,
            "city": info.city if info else "",
            "sector": info.sector if info else "",
            "activity": info.activity if info else "",
        }

    @api.put("/companies/{id}")
    def edit_company(id: int, body: CompanyForm, u=auth, db=dependency):
        role(u, "employer")
        if id != u.company_id:
            raise HTTPException(403, "Cette fiche relève d’un autre employeur.")
        info = db.get(EmployerDetails, id) or EmployerDetails(company_id=id)
        for k, v in body.model_dump().items():
            setattr(info, k, v)
        db.add(info)
        commit(db, u, "Actualisation de la fiche employeur")
        return public(info)
