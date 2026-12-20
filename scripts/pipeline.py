"""Simulation locale historique. La livraison CI-CD exécute tous les contrôles."""

import argparse
import subprocess
from pathlib import Path

JOBS = ("api", "browser", "evaluation", "load", "delivery")


def plan(paths):
    selected = set()
    for raw in paths:
        path = raw.replace("\\", "/").removeprefix("./")
        if path.startswith("docs/") or path.endswith(".md"):
            continue
        if path.startswith("frontend/"):
            selected.update(("browser", "delivery"))
        elif path.startswith("tests/load/"):
            selected.add("load")
        elif path.startswith("monitoring/"):
            selected.add("delivery")
        else:
            selected.update(JOBS)
    return [name for name in JOBS if name in selected]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="*")
    parser.add_argument("--base")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    paths = args.files
    if args.base:
        diff = subprocess.run(
            ["git", "diff", "--no-renames", "--name-only", "-z", args.base, "HEAD"],
            capture_output=True,
        )
        paths = (
            diff.stdout.decode().strip("\0").split("\0") if diff.returncode == 0 else []
        )
    selected = plan(paths) if paths else list(JOBS)
    print("Fichiers :", ", ".join(paths) or "vérification complète")
    print("Jobs :", ", ".join(selected) or "documentation uniquement")
    if args.output:
        with args.output.open("a", encoding="utf-8") as output:
            for job in JOBS:
                print(f"{job}={str(job in selected).lower()}", file=output)


if __name__ == "__main__":
    main()
