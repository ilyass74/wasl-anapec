from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, select

from .database import Candidate, Company, Token, User
from .security import hash_password


class Assignment(BaseModel):
    role: Literal["candidate", "employer", "advisor", "admin"]
    company_id: int | None = None


class Account(Assignment):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=200)
    password: str = Field(min_length=10, max_length=200)


def routes(api, auth, dependency, role, record, commit, actor):
    def assign(db, user, body):
        company_id = None
        if body.role == "employer":
            if not body.company_id:
                raise HTTPException(422, "Précisez l’entreprise de rattachement.")
            company_id = record(db, Company, body.company_id).id
        if body.role == "candidate" and not user.candidate_id:
            c = Candidate(name=user.name)
            db.add(c)
            db.flush()
            user.candidate_id = c.id
        user.company_id = company_id
        user.role = body.role

    @api.get("/admin/users")
    def accounts(u=auth, db=dependency):
        role(u, "admin")
        return [actor(x) for x in db.scalars(select(User).order_by(User.name, User.id))]

    @api.post("/admin/users")
    def create(body: Account, u=auth, db=dependency):
        role(u, "admin")
        email = body.email.strip().lower()
        if "@" not in email:
            raise HTTPException(422, "Adresse électronique invalide.")
        if db.scalar(select(User.id).where(User.email == email)):
            raise HTTPException(409, "Adresse déjà utilisée.")
        target = User(
            name=body.name.strip(), email=email, password=hash_password(body.password)
        )
        assign(db, target, body)
        db.add(target)
        commit(db, u, "Création d’un accès " + body.role)
        return actor(target)

    @api.patch("/admin/users/{id}/role")
    def change(id: int, body: Assignment, u=auth, db=dependency):
        role(u, "admin")
        target = record(db, User, id)
        if target.id == u.id:
            raise HTTPException(
                409, "Votre propre accès doit être modifié par un autre administrateur."
            )
        assign(db, target, body)
        db.execute(delete(Token).where(Token.user_id == id))
        commit(db, u, f"Réaffectation du compte {id}")
        return actor(target)
