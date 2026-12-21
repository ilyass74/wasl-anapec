"""Contrôler les seuils du projet sur SonarQube Server en mode standard."""

import json
import os
import sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def validate(conditions):
    rules = {c["metric"]: c for c in conditions}

    def strict(metric, operator, limit):
        rule = rules.get(metric)
        if not rule or rule["op"] != operator:
            return False
        value = float(rule["error"])
        return value >= limit if operator == "LT" else value <= limit

    if not strict("new_coverage", "LT", 80):
        raise ValueError("Couverture du nouveau code requise à 80 % ou plus.")
    if not strict("new_duplicated_lines_density", "GT", 3):
        raise ValueError("Duplication du nouveau code limitée à 3 %.")
    if not strict("new_violations", "GT", 0):
        for metric in ("new_bugs", "new_vulnerabilities"):
            if not strict(metric, "GT", 0):
                raise ValueError(f"Seuil zéro manquant pour {metric}")


def get(method, **params):
    base = os.environ["SONAR_HOST_URL"].rstrip("/")
    request = Request(
        f"{base}/api/qualitygates/{method}?{urlencode(params)}",
        headers={"Authorization": "Bearer " + os.environ["SONAR_TOKEN"]},
    )
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def check_measures(measures):
    required = {
        "coverage": (80, 100),
        "duplicated_lines_density": (0, 3),
        "bugs": (0, 0),
        "vulnerabilities": (0, 0),
    }
    values = {m["metric"]: float(m["value"]) for m in measures}
    failed = []
    for key, (minimum, maximum) in required.items():
        value = values.get(key)
        print(key, value)
        if value is None or not minimum <= value <= maximum:
            failed.append(key)
    if failed:
        raise ValueError(
            "Mesures SonarQube hors seuil ou absentes " + ", ".join(failed)
        )


if __name__ == "__main__" and sys.argv[1:] == ["--report"]:
    data = json.loads(Path("sonar-measures.json").read_text(encoding="utf8"))
    check_measures(data["component"]["measures"])
elif __name__ == "__main__":
    gate = get("get_by_project", project="wasl")["qualityGate"]
    validate(get("show", name=gate["name"])["conditions"])
    print("Seuils SonarQube conformes", gate["name"])
