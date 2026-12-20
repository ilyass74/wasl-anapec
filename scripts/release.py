"""Assemble uniquement les fichiers d’exécution dans un répertoire neuf."""

from pathlib import Path
from shutil import copy2, copytree, ignore_patterns


def build(target=Path("release")):
    target.mkdir()
    for folder in (
        "backend/app",
        "backend/migrations",
        "frontend",
        "data/references",
        "ai/embeddings",
        "ai/matching",
        "ai/preprocessing",
    ):
        copytree(
            folder, target / folder, ignore=ignore_patterns("__pycache__", "*.pyc")
        )
    (target / "pipelines").mkdir()
    for path in (
        "pipelines/seed.py",
        "requirements.txt",
        "model.joblib",
        "model.sha256",
    ):
        copy2(path, target / path)


if __name__ == "__main__":
    build()
