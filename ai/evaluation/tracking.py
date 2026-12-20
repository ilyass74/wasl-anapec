"""Envoi explicite des mesures agrégées vers une instance MLflow locale."""

import json
import time
from urllib.parse import urlparse
from urllib.request import Request, urlopen


def track(uri, report):
    if urlparse(uri).hostname not in {"localhost", "127.0.0.1", "mlflow"}:
        raise ValueError("Le suivi doit rester local.")

    def post(path, data):
        req = Request(
            uri.rstrip("/") + "/api/2.0/mlflow/" + path,
            data=json.dumps(data).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(req, timeout=15) as response:
            return json.load(response)

    start = int(time.time() * 1000)
    run = post(
        "runs/create",
        {
            "experiment_id": "0",
            "start_time": start,
            "tags": [
                {"key": "jeu", "value": "diagnostic-synthetique"},
                {"key": "modele", "value": report["modele"]},
            ],
        },
    )["run"]["info"]["run_id"]
    metrics = [
        {
            "key": method + "_" + key.replace("@", "_at_"),
            "value": value,
            "timestamp": start,
            "step": 0,
        }
        for method, values in report["resultats"].items()
        for key, value in values.items()
    ]
    post(
        "runs/log-batch",
        {
            "run_id": run,
            "metrics": metrics,
            "params": [{"key": "requetes", "value": str(report["requetes"])}],
        },
    )
    post(
        "runs/update",
        {"run_id": run, "status": "FINISHED", "end_time": int(time.time() * 1000)},
    )
    return run
