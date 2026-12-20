"""Vérifier le routage local dans un dépôt temporaire."""

import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.pipeline import plan

with TemporaryDirectory() as root:

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

    git("init", "-q")
    source = Path("frontend/style.css")
    copy = Path(root) / source
    copy.parent.mkdir()
    copy.write_bytes(source.read_bytes())
    git("add", source.as_posix())
    git(
        "-c",
        "user.name=Recette locale",
        "-c",
        "user.email=qa@example.test",
        "commit",
        "-qm",
        "État initial",
    )
    copy.write_bytes(copy.read_bytes() + b"\n/* Essai de routage */\n")
    changed = git("diff", "--name-only", "HEAD").splitlines()
    assert plan(changed) == ["browser", "delivery"]
    print("Modification isolée :", changed, "=>", plan(changed))
