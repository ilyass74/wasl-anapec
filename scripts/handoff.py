"""Constituer une archive locale depuis une liste explicite de sources et preuves."""

import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    "requirements-dev.txt",
    "sonar-project.properties",
    "pyproject.toml",
    "README.md",
    "requirements.txt",
    "Dockerfile",
    "docker-compose.yml",
    ".dockerignore",
    ".gitignore",
    ".env.example",
]
DIRECTORIES = [
    "performance",
    "backend",
    "frontend",
    "data",
    "ai",
    "pipelines",
    "monitoring",
    "scripts",
    "infrastructure",
    "tests",
    "docs",
    ".github",
]
EXTENSIONS = {
    ".py",
    ".js",
    ".html",
    ".css",
    ".md",
    ".png",
    ".yml",
    ".lock",
    ".json",
    ".jmx",
    ".ps1",
    ".jtl",
    ".txt",
    ".woff2",
    ".svg",
    ".ttf",
}


def build():
    target = ROOT / "handoff"
    target.mkdir(exist_ok=True)
    report = target / "Rapport-WASL-MLOps.pdf"
    archive = target / "WASL-transfert.zip"
    items = [ROOT / name for name in FILES]
    for directory in DIRECTORIES:
        items.extend(
            p
            for p in sorted((ROOT / directory).rglob("*"))
            if p.is_file()
            and p.suffix in EXTENSIONS
            and not p.is_symlink()
            and "__pycache__" not in p.parts
        )
    with ZipFile(archive, "w", ZIP_DEFLATED, compresslevel=6) as z:
        for p in items:
            z.write(p, p.relative_to(ROOT).as_posix())
        z.write(report, report.name)
    with ZipFile(archive) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(set(z.namelist()))
        assert all(
            ".env" not in Path(name).parts and ".local" not in Path(name).parts
            for name in z.namelist()
        )
        assert {
            "docs/HANDOFF.md",
            "docs/tp4.json",
            "frontend/app.js",
            ".github/workflows/ci-cd.yml",
            report.name,
        }.issubset(z.namelist())
        print(len(z.namelist()), "fichiers vérifiés")
    hashes = [
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}"
        for p in [archive, report]
    ]
    (target / "WASL-SHA256.txt").write_text("\n".join(hashes) + "\n", encoding="ascii")


if __name__ == "__main__":
    build()
