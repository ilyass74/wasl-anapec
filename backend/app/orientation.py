"""Orientation indicative, indépendante du classement des candidatures."""

import hashlib
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from typing import Annotated

import joblib
from fastapi import APIRouter, HTTPException
from prometheus_client import Counter
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

router = APIRouter()
ROOT = Path(__file__).resolve().parents[2]
PREDICTIONS = Counter("wasl_predictions_total", "Suggestions de métier", ["classe"])
Skill = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
]


class Skills(BaseModel):
    model_config = ConfigDict(extra="forbid")
    skills: list[Skill] = Field(min_length=1, max_length=30)


@lru_cache(maxsize=1)
def get_model():
    try:
        data = (ROOT / "model.joblib").read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        manifest = (ROOT / "model.sha256").read_text(encoding="ascii").strip()
        if manifest != f"{digest}  model.joblib":
            raise ValueError("Empreinte du modèle invalide")
        return joblib.load(BytesIO(data)), digest
    except (OSError, ValueError, EOFError) as error:
        raise HTTPException(503, "Modèle d’orientation indisponible.") from error


@router.get("/health")
def readiness():
    _, digest = get_model()
    return {"status": "UP", "sha256": digest}


@router.post("/predict")
def predict(body: Skills):
    model, _ = get_model()
    features = {s.casefold(): 1 for s in body.skills}
    if not features.keys() & model[0].vocabulary_.keys():
        raise HTTPException(422, "Aucune compétence du référentiel reconnue.")
    title = str(model.predict([features])[0])
    PREDICTIONS.labels(classe=title).inc()
    return {"prediction": title}
