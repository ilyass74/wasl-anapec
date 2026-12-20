"""Téléchargement reprenable et vérifié du modèle ONNX multilingue."""

import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(".local/minilm")
REPO = "Xenova/paraphrase-multilingual-MiniLM-L12-v2"
REVISION = "2c4055b12046f11709e9df2c122e59ffbdc2f900"


def install():
    ROOT.mkdir(parents=True, exist_ok=True)
    with urlopen(
        f"https://huggingface.co/api/models/{REPO}/revision/{REVISION}?blobs=true",
        timeout=60,
    ) as response:
        siblings = {x["rfilename"]: x for x in json.load(response)["siblings"]}
    for remote, local in [
        ("tokenizer.json", "tokenizer.json"),
        ("onnx/model_quantized.onnx", "model.onnx"),
    ]:
        meta = siblings[remote]
        size = meta["size"]
        sha = meta.get("lfs", {}).get("sha256")
        dest = ROOT / local

        def valid(path):
            if not path.exists() or path.stat().st_size != size:
                return False
            if sha:
                return hashlib.sha256(path.read_bytes()).hexdigest() == sha
            return (
                hashlib.sha1(
                    b"blob " + str(size).encode() + b"\0" + path.read_bytes()
                ).hexdigest()
                == meta["blobId"]
            )

        if valid(dest):
            continue
        parts = ROOT / (local + ".chunks")
        parts.mkdir(exist_ok=True)
        chunk = 2 * 1024 * 1024

        def fetch(start):
            end = min(size, start + chunk) - 1
            part = parts / str(start)
            if part.exists() and part.stat().st_size == end - start + 1:
                return part
            for attempt in range(6):
                try:
                    url = f"https://huggingface.co/{REPO}/resolve/{REVISION}/{remote}?segment={start}"
                    req = Request(url, headers={"Range": f"bytes={start}-{end}"})
                    with urlopen(req, timeout=90) as r:
                        if r.status != 206 or not r.headers.get(
                            "Content-Range", ""
                        ).startswith(f"bytes {start}-{end}/"):
                            raise ValueError("Plage de téléchargement inattendue.")
                        data = r.read()
                    if len(data) != end - start + 1:
                        raise ValueError("Segment incomplet")
                    part.write_bytes(data)
                    return part
                except Exception:
                    if attempt == 5:
                        raise
                    time.sleep(2**attempt)

        with ThreadPoolExecutor(max_workers=4) as pool:
            paths = list(pool.map(fetch, range(0, size, chunk)))
        tmp = ROOT / (local + ".assembled")
        with tmp.open("wb") as out:
            for p in paths:
                out.write(p.read_bytes())
        if not valid(tmp):
            raise ValueError("Empreinte de modèle incorrecte")
        tmp.replace(dest)
        for p in paths:
            p.unlink()
        parts.rmdir()
    (ROOT / "revision").write_text(REVISION, encoding="ascii")


if __name__ == "__main__":
    install()
