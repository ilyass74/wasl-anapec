# Évaluation et exploitation du modèle

Le classement et l’orientation sont deux services distincts. La [procédure de livraison](RECETTE-TP.md) décrit l’apprentissage supervisé, les contrôles et le déploiement de l’orientation. Les mesures ci-dessous concernent le classement.

`python -m ai.evaluation.benchmark` compare mots-clés, TF-IDF et classement hybride. En mode MiniLM, la similarité sémantique seule est également évaluée. Le jeu contient douze requêtes fictives, onze offres et un jugement de pertinence construit par requête. La précision à trois atteint au maximum un tiers dans ce protocole. Le rapport JSON distingue les métriques de classement et le coût d’inférence.

Le benchmark de volume s’exécute avec `python -m scripts.benchmark_full`. Il mesure l’initialisation puis un classement complet sur mille profils en base temporaire. Les temps varient selon le cache, la machine et les processus concurrents.

Le téléchargement explicite `python scripts/model.py` utilise une révision de modèle fixe, des segments reprenables et une vérification d’empreinte. Pour la variante Python, installer `ai/embeddings/requirements.txt` puis définir `MATCH_ENCODER=minilm`. L’inférence fonctionne ensuite hors ligne.

Le profil Compose `experiments` prévoit MLflow sur le port 5017. Si `MLFLOW_TRACKING_URI` désigne cette instance locale, le script transmet les métriques agrégées. Les avis humains historisés constituent une source potentielle pour une étude ultérieure. Aucun modèle supervisé n’a été entraîné sur ces avis. Une évaluation réelle demanderait des jugements indépendants, un découpage temporel et une analyse par métier et par niveau de complétude.

