"""Import transactionnel de profils JSON ou CSV. Identifiant source obligatoire."""

import argparse
import csv
import json
from pathlib import Path

from backend.app.catalog import sync_skills
from backend.app.database import Candidate, Imported, Session
from backend.app.events import enqueue
from backend.app.main import Profile


def ingest(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = (
            json.load(f) if path.suffix.lower() == ".json" else list(csv.DictReader(f))
        )
    count = 0
    with Session.begin() as db:
        for row in rows:
            key = str(row["source_id"]).strip()
            name = str(row["name"]).strip()
            if not key or not name or len(key) > 100 or len(name) > 120:
                raise ValueError("Identité source invalide")
            data = row.copy()
            for field in ["skills", "languages"]:
                if isinstance(data.get(field), str):
                    data[field] = data[field].split("|")
            for field in ["experience", "education"]:
                if data.get(field) == "":
                    data[field] = None
            profile = Profile.model_validate(data)
            source = db.get(Imported, key)
            obj = (
                db.get(Candidate, source.candidate_id)
                if source
                else Candidate(name=name)
            )
            obj.name = name
            for k, v in profile.model_dump().items():
                setattr(obj, k, v)
            if not source:
                db.add(obj)
                db.flush()
                db.add(Imported(source_id=key, candidate_id=obj.id))
                db.flush()
            sync_skills(db, obj)
            enqueue(db, "candidate", obj.id)
            count += 1
    return count


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("file", type=Path)
    print(ingest(p.parse_args().file))
