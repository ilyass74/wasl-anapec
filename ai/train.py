"""Apprendre à suggérer un métier à partir de compétences synthétiques."""

import hashlib
import json
import random
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory

import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

from data.references.occupations import CATALOG

MIN_F1 = 0.90


def examples():
    rng = random.Random(42)
    vocabulary = sorted({s.casefold() for _, _, row in CATALOG for s in row.split("|")})
    rows = {}
    for title, _, row in CATALOG:
        skills = sorted(s.casefold() for s in row.split("|"))
        other = sorted(set(vocabulary) - set(skills))
        for group in rng.sample(list(combinations(skills, 3)), 100):
            extras = rng.sample(other, rng.randrange(3))
            key = tuple(sorted((*group, *extras)))
            if key in rows:
                raise ValueError("Profil synthétique dupliqué")
            rows[key] = title
    return [dict.fromkeys(key, 1) for key in rows], list(rows.values())


def validate(score, threshold=MIN_F1):
    if not threshold <= score <= 1:
        raise ValueError(f"F1 macro insuffisant ({score:.4f}, minimum {threshold})")


def train():
    import mlflow

    for name in ("model.joblib", "model.sha256", "training.json"):
        Path(name).unlink(missing_ok=True)
    mlflow.set_tracking_uri("sqlite:///mlflow.db")
    mlflow.set_experiment("WASL-orientation")
    features, labels = examples()
    x_train, x_val, y_train, y_val = train_test_split(
        features, labels, stratify=labels, test_size=0.2, random_state=42
    )
    trials = []
    with TemporaryDirectory() as directory:
        for classifier in (
            LogisticRegression(max_iter=1000),
            RandomForestClassifier(n_estimators=100, random_state=42),
        ):
            name = type(classifier).__name__
            with mlflow.start_run(run_name=name) as run:
                model = make_pipeline(DictVectorizer(), classifier)
                model.fit(x_train, y_train)
                predictions = model.predict(x_val)
                metrics = {
                    "accuracy": float(accuracy_score(y_val, predictions)),
                    "f1_macro": float(f1_score(y_val, predictions, average="macro")),
                }
                mlflow.log_params(classifier.get_params())
                mlflow.log_params({"model_type": name, "split_seed": 42})
                mlflow.log_metrics(metrics)
                path = Path(directory) / f"{name}.joblib"
                joblib.dump(model, path, compress=3)
                mlflow.log_artifact(str(path), "model")
                trials.append({"name": name, "run_id": run.info.run_id, **metrics})
        best = max(trials, key=lambda t: t["f1_macro"])
        report = {
            "train": len(y_train),
            "validation": len(y_val),
            "trials": trials,
            "selected": best["name"],
            "minimum_f1": MIN_F1,
        }
        summary = json.dumps(report, indent=2)
        print(summary)
        Path("training.json").write_text(summary, encoding="utf8")
        validate(best["f1_macro"])
        data = (Path(directory) / f"{best['name']}.joblib").read_bytes()
        Path("model.joblib").write_bytes(data)
        digest = hashlib.sha256(data).hexdigest()
        Path("model.sha256").write_text(f"{digest}  model.joblib\n", encoding="ascii")


if __name__ == "__main__":
    train()
