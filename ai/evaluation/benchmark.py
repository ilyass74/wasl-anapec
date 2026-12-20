"""Évaluation synthétique sur douze requêtes indépendantes des profils générés."""

import json
import math
import os
import statistics
import time
from pathlib import Path
from types import SimpleNamespace

from sklearn.feature_extraction.text import TfidfVectorizer

from ai.embeddings.local import ENABLED, embed, version
from ai.matching.engine import norm, score
from data.references.occupations import CATALOG

QUERIES = [
    ("Tenue des comptes et règlement des factures", ["Sage", "Facturation"], 1),
    (
        "Coordonner les livraisons et les mouvements en entrepôt",
        ["Inventaire", "WMS"],
        0,
    ),
    ("Bring data from source systems into a warehouse", ["SQL", "ETL"], 3),
    ("استقبال المسافرين وإدارة حجوزات الغرف", ["Accueil", "Réservation"], 5),
    ("Plan the irrigation schedule for an orchard", [], 7),
    ("Réception et orientation des clients à l’hôtel", [], 5),
    (
        "Contrôle de la conformité du coffrage et organisation des ouvriers",
        ["Lecture de plans"],
        6,
    ),
    ("Electrical troubleshooting on a production line", [], 2),
    ("Contrôle des prélèvements et consignation des résultats", ["Traçabilité"], 8),
    (
        "Préparation et suivi des commandes auprès des clients professionnels",
        ["Excel"],
        4,
    ),
    ("Develop and maintain business software", ["Git"], 9),
    ("تطوير نماذج التنبؤ وتحليل النتائج", ["Python"], 10),
]


def document(row):
    return " ".join([row.title, row.description, *row.skills])


def run():
    jobs = [
        SimpleNamespace(
            title=t,
            description=d,
            skills=s.split("|")[:6],
            city="Rabat",
            education=3,
            experience=24,
            languages=["Français"],
        )
        for t, d, s in CATALOG
    ]
    candidates = [
        SimpleNamespace(
            title=t,
            description="",
            skills=s,
            city="Rabat",
            education=3,
            experience=24,
            languages=["Français"],
        )
        for t, s, _ in QUERIES
    ]
    corpus = [document(x) for x in jobs]
    queries = [document(x) for x in candidates]
    model = TfidfVectorizer(strip_accents="unicode")
    index = model.fit_transform(corpus)
    out = {}
    methods = ["mots_cles", "tfidf", "hybride"] + (["semantique"] if ENABLED else [])
    for method in methods:
        times = []
        metrics = []
        for i, person in enumerate(candidates):
            start = time.perf_counter()
            if method == "mots_cles":
                tokens = set(norm(queries[i]).split())
                scores = [len(tokens & set(norm(doc).split())) for doc in corpus]
            elif method == "tfidf":
                scores = (model.transform([queries[i]]) @ index.T).toarray()[0]
            elif method == "semantique":
                scores = [float(embed(queries[i]) @ embed(doc)) for doc in corpus]
            else:
                scores = [score(person, j)["score"] or 0 for j in jobs]
            times.append((time.perf_counter() - start) * 1000)
            rank = (
                sorted(range(len(scores)), key=lambda k: (-scores[k], k)).index(
                    QUERIES[i][2]
                )
                + 1
            )
            metrics.append(
                [
                    int(rank <= 3) / 3,
                    int(rank <= 3),
                    1 / math.log2(rank + 1) if rank <= 3 else 0,
                    1 / rank,
                ]
            )
        out[method] = {
            k: round(statistics.mean(x), 4)
            for k, x in zip(["precision@3", "rappel@3", "ndcg@3", "mrr"], zip(*metrics))
        }
        out[method]["latence_mediane_ms"] = round(statistics.median(times), 2)
        out[method]["paires_par_seconde"] = round(
            len(corpus) * len(queries) * 1000 / sum(times), 1
        )
    report = {
        "modele": version(),
        "requetes": len(queries),
        "offres": len(jobs),
        "pertinents_par_requete": 1,
        "resultats": out,
    }
    if uri := os.getenv("MLFLOW_TRACKING_URI"):
        from .tracking import track

        report["mlflow_run"] = track(uri, report)
    path = Path("docs/evaluation-" + ("minilm" if ENABLED else "lexicale") + ".json")
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(report)


if __name__ == "__main__":
    run()
