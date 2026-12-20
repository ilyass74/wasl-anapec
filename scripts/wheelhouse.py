"""Vérifier les roues CPython pour une installation hors ligne."""

import hashlib
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen

from packaging.tags import compatible_tags, cpython_tags
from packaging.utils import parse_wheel_filename


def read(url, headers=None):
    for i in range(6):
        try:
            with urlopen(Request(url, headers=headers or {}), timeout=75) as r:
                return r.read()
        except Exception:
            if i == 5:
                raise
            time.sleep(i + 1)


def prepare():
    out = Path(os.getenv("WHEEL_DIR", ".local/wheels"))
    out.mkdir(parents=True, exist_ok=True)
    plats = [f"manylinux_2_{x}_x86_64" for x in range(36, 16, -1)] + [
        "manylinux2014_x86_64",
        "manylinux2010_x86_64",
    ]
    py = (3, 12)
    if os.getenv("WHEEL_TARGET") == "windows":
        plats = ["win_amd64"]
        py = (3, 13)
    ranks = {
        t: i
        for i, t in enumerate(
            [
                *cpython_tags(py, platforms=plats),
                *compatible_tags(py, interpreter=f"cp{py[0]}{py[1]}", platforms=plats),
            ]
        )
    }

    def choose(spec):
        name, version = spec.split("==")
        choices = []
        for f in json.loads(read(f"https://pypi.org/pypi/{name}/{version}/json"))[
            "urls"
        ]:
            if f["filename"].endswith(".whl"):
                _, _, _, tags = parse_wheel_filename(f["filename"])
                indices = [ranks[t] for t in tags if t in ranks]
                if indices:
                    choices.append((min(indices), f["filename"], f))
        if not choices:
            raise ValueError("Aucune roue pour " + spec)
        return min(choices)[2]

    specs = (
        Path(os.getenv("WHEEL_LOCK", "infrastructure/requirements-linux.lock"))
        .read_text()
        .splitlines()
    )
    with ThreadPoolExecutor(max_workers=6) as pool:
        files = list(pool.map(choose, specs))
    parts = out / "parts"
    parts.mkdir(exist_ok=True)
    chunks = []
    for f in files:
        dest = out / f["filename"]
        if (
            dest.exists()
            and hashlib.sha256(dest.read_bytes()).hexdigest() == f["digests"]["sha256"]
        ):
            continue
        for start in range(0, f["size"], 1024 * 1024):
            chunks.append((f, start, min(start + 1024 * 1024, f["size"]) - 1))

    def download(args):
        f, start, end = args
        fragment = parts / (f["filename"] + "." + str(start))
        if fragment.exists() and fragment.stat().st_size == end - start + 1:
            return
        data = read(f["url"], {"Range": f"bytes={start}-{end}"})
        if len(data) != end - start + 1:
            raise ValueError(fragment)
        fragment.write_bytes(data)

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(download, chunks))
    for f in files:
        dest = out / f["filename"]
        pieces = [
            parts / (f["filename"] + "." + str(i))
            for i in range(0, f["size"], 1024 * 1024)
        ]
        if all(p.exists() for p in pieces):
            data = b"".join(p.read_bytes() for p in pieces)
            if hashlib.sha256(data).hexdigest() != f["digests"]["sha256"]:
                raise ValueError(dest)
            dest.write_bytes(data)
            for p in pieces:
                p.unlink()
    print(len(files), "roues vérifiées")


if __name__ == "__main__":
    prepare()
