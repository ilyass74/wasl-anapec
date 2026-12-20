# Reprise du projet WASL

## Démarrage sur le poste de démonstration

Depuis PowerShell, ouvrir la racine du projet puis exécuter les commandes suivantes avec Docker Desktop actif.

```powershell
.\scripts\start.ps1
docker compose ps
python scripts/demo-check.py
```

Ouvrir http://127.0.0.1:8765 et choisir le compte de démonstration voulu. Les identifiants locaux figurent dans le README. La base de travail de PostgreSQL est persistante. Pour fermer les services, exécuter `docker compose down`. Les secrets, les dossiers existants, les environnements virtuels, les caches et les poids du modèle sont exclus du paquet de transfert.

Sur une autre machine, décompresser l’archive, ouvrir le dossier contenant le README et installer Docker Desktop. Pour reproduire le mode multilingue, exécuter `python scripts/model.py` avant le tout premier démarrage. Le script contrôle les empreintes du modèle. Pour un premier lancement léger, le script de démarrage choisit automatiquement le moteur lexical en l’absence des poids. Si une image plus ancienne existe déjà, utiliser `.\scripts\start.ps1 -Rebuild`.

## Démonstration orale en cinq minutes

1. **Conseiller.** Ouvrir le registre, filtrer les entretiens par ville et exporter les résultats. Ouvrir une candidature puis revenir au registre. Les mêmes filtres doivent être visibles.
2. **Lecture du score.** Comparer une compétence absente et une formation inconnue. Déplier « Comment lire le score ? ». Expliquer que le dénominateur dépend du poids renseigné. La décision est prise par un humain.
3. **Recruteur et candidat.** Ouvrir une offre, comparer deux profils, puis retrouver une candidature depuis l’espace candidat. Après un dépôt, le bouton de suivi remplace la commande de candidature.
4. **MLOps.** Présenter le fichier de workflow, les six jobs obligatoires sur main, les résultats JMeter et la page Exploitation. Distinguer la qualité du classement, la latence HTTP et la disponibilité dans la durée.

## Rejouer les contrôles locaux

Utiliser Python 3.13 et Edge sur Windows. Dans un premier terminal, préparer une base de recette isolée. Employer un nouveau nom de base si une recette précédente doit être conservée.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
$env:DATABASE_URL="sqlite:///.local/recette.db"
New-Item -ItemType Directory -Force .local
.\.venv\Scripts\python -m uvicorn backend.app.main:app --port 8766
```

Dans un second terminal, depuis la même racine, exécuter les contrôles.

```powershell
.\.venv\Scripts\python -m scripts.validate_change
.\.venv\Scripts\python -m pytest -q backend/tests
.\.venv\Scripts\python tests/browser.py
.\.venv\Scripts\python -m ai.evaluation.benchmark
```

La démonstration Git utilise un dépôt temporaire, ajoute un commentaire CSS et vérifie le plan de jobs. Pour tester un autre fichier, exécuter `python scripts/pipeline.py ai/matching/engine.py`. Cette simulation historique reste locale. Sur GitHub, les demandes de fusion lancent la qualité et les tests. La livraison complète part sur main. Suivre la [procédure CI/CD](RECETTE-TP.md).

## JMeter et supervision

Installer Apache JMeter 5.6.3 et Java 17. Placer le dossier bin de JMeter dans le PATH ou appeler son exécutable par chemin complet. Le plan vise uniquement le serveur de recette local. Utiliser un nouveau nom de fichier à chaque exécution.

```powershell
jmeter.bat -n -t tests/load/atelier.jmx -Jport=8766 -l .local/tp4.jtl
python tests/load/check.py .local/tp4.jtl
```

Le contrôle demande 20 mesures par route, zéro erreur et un 95e centile inférieur ou égal à 2 000 ms sur chaque route. Ce seuil est pédagogique. Examiner les réponses et les journaux avant toute modification du seuil. Avec le profil monitoring, Prometheus lit les métriques toutes les 15 secondes. Vérifier les règles sur http://127.0.0.1:9097/rules. Les alertes sont locales, sans canal de notification externe.

## Reprise après incident

- Si le port 8765 est indisponible, examiner `docker compose ps -a` et `docker compose logs --tail 80 web db`. Attendre la fin du chargement CPU avant le premier essai.
- Si les poids sont absents, relancer le téléchargement vérifié ou sélectionner le moteur lexical dans .env puis reconstruire.
- En cas de traitement en échec, consulter l’historique d’exploitation et `docker compose logs --tail 60 maintenance`. Rejouer `docker compose exec web python -m pipelines.maintenance` après correction.
- Avant de migrer des données réelles, valider les habilitations, la stratégie de sauvegarde et la gestion des données personnelles. Les limites détaillées figurent dans IMPLEMENTATION_STATUS.md.

