"""Contrôler les 200 requêtes prévues, y compris les assertions JMeter."""

import csv
import math
import sys
from pathlib import Path


def check(path, max_p95=500, max_error=0.01):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 200 or any(row["label"] != "Orientation" for row in rows):
        raise ValueError("Le plan doit produire exactement 200 prédictions.")
    times = sorted(int(row["elapsed"]) for row in rows)
    if times[0] < 0:
        raise ValueError("Durée négative")
    errors = sum(
        r["success"].lower() != "true" or r["responseCode"] != "200" for r in rows
    )
    rate = errors / len(rows)
    p95 = times[math.ceil(len(rows) * 0.95) - 1]
    print(f"{len(rows)} requêtes, {rate:.2%} d’erreurs, P95 {p95} ms")
    if rate > max_error or p95 > max_p95:
        raise ValueError("Seuil de performance dépassé")
    return rate, p95


if __name__ == "__main__":
    check(sys.argv[1] if len(sys.argv) > 1 else "results.jtl")
