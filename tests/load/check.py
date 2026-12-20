import csv
import json
import math
import sys
from pathlib import Path

source = Path(sys.argv[1])
with source.open(encoding="utf-8-sig") as stream:
    rows = list(csv.DictReader(stream))
report = {}
for name in ["Santé", "Portail", "Contrat API"]:
    samples = [row for row in rows if row["label"] == name]
    times = sorted(int(r["elapsed"]) for r in samples)
    if len(times) != 20:
        raise SystemExit(f"{name} : {len(times)} résultats sur 20")
    report[name] = dict(
        samples=len(times),
        errors=sum(
            r["success"] != "true" or r["responseCode"] != "200" for r in samples
        ),
        p95_ms=times[math.ceil(0.95 * len(times)) - 1],
        maximum_ms=max(times),
    )
print(report)
source.with_suffix(".json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
)
if len(rows) != 60 or any(x["errors"] or x["p95_ms"] > 2000 for x in report.values()):
    raise SystemExit("Échec du contrôle de charge")
