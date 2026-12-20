"""Vérifie le service et l’identité exacte du modèle du paquet testé."""

import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen


def smoke(url, manifest):
    def fetch(path, payload=None):
        req = Request(
            url.rstrip("/") + path,
            data=json.dumps(payload).encode() if payload else None,
            headers={"Content-Type": "application/json"},
        )
        with urlopen(req, timeout=20) as res:
            if res.status != 200:
                raise ValueError(path)
            return res.read().decode()

    health = json.loads(fetch("/health"))
    expected = Path(manifest).read_text().split()[0]
    if health != {"status": "UP", "sha256": expected}:
        raise ValueError("Le modèle servi diffère de la version validée.")
    for path in ("/", "/docs", "/api/v1/health"):
        fetch(path)
    response = json.loads(fetch("/predict", {"skills": ["Python", "SQL", "ETL"]}))
    if response.get("prediction") != "Ingénieur data":
        raise ValueError(response)
    metrics = fetch("/metrics")
    if (
        "wasl_predictions_total{" not in metrics
        or "http_requests_total{" not in metrics
    ):
        raise ValueError("Métriques absentes")
    print("WASL OK", expected)


if __name__ == "__main__":
    smoke(*sys.argv[1:])
