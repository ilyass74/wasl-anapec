"""Encodeur multilingue local. Aucun appel réseau à l’inférence."""

import os
from functools import lru_cache
from pathlib import Path

import numpy as np

MODEL_DIR = Path(os.getenv("MODEL_DIR", ".local/minilm"))
ENABLED = os.getenv("MATCH_ENCODER", "lexical") == "minilm"


@lru_cache(maxsize=1)
def runtime():
    import onnxruntime as ort
    from tokenizers import Tokenizer

    tokenizer = Tokenizer.from_file(str(MODEL_DIR / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=128)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    model = ort.InferenceSession(
        (MODEL_DIR / "model.onnx").read_bytes(),
        sess_options=options,
        providers=["CPUExecutionProvider"],
    )
    return tokenizer, model


@lru_cache(maxsize=4096)
def embed(text):
    tokenizer, model = runtime()
    encoded = tokenizer.encode(text)
    feeds = {
        "input_ids": np.array([encoded.ids], dtype=np.int64),
        "attention_mask": np.array([encoded.attention_mask], dtype=np.int64),
        "token_type_ids": np.array([encoded.type_ids], dtype=np.int64),
    }
    hidden = model.run(None, {i.name: feeds[i.name] for i in model.get_inputs()})[0]
    pooled = hidden[0].mean(axis=0) if hidden.ndim == 3 else hidden[0]
    return pooled / max(float(np.linalg.norm(pooled)), 1e-12)


def version():
    return (
        "minilm-multilingue-" + (MODEL_DIR / "revision").read_text().strip()[:10]
        if ENABLED
        else "lexical-hybride-1"
    )
