# WASL · Procédure de livraison et preuves de recette

**20 décembre 2026 · Validation locale réussie. La recette distante reste ouverte.**

Le TP intégrateur décrit Iris. WASL reprend la chaîne technique pour suggérer un métier à partir de compétences. Le classement des candidatures reste indépendant. Aucun candidat n’est accepté ou refusé sur la base de cette suggestion.

## 1. Résultats contrôlés

| Étape du TP | Preuve locale | Portée |
|---|---|---|
| Git et GitHub Actions, § 6 et 12–13 | Dépôt local initialisé sur main. Le test de structure vérifie les dépendances des six jobs. | Aucun dépôt distant configuré, aucun push ni exécution hébergée. |
| Ruff et Black, § 9 | 45 fichiers Python contrôlés. Ruff E, F, I et Black à 88 caractères. | Import inutilisé et formatage incorrect rejetés sur des fichiers temporaires. |
| Pytest, § 9 | 27 tests réussis. 90,94 % des instructions Python mesurées. JUnit et couverture XML générés. | Python 3.13.3 sous Windows. Une dépréciation AnyIO dans Starlette. La CI cible Python 3.11 Linux. |
| SonarQube, § 9.3–9.5 | Les tests rejettent les quatre seuils affaiblis et une règle manquante. | La configuration et l’attente du verdict sont codées. Aucun scan distant exécuté. La couverture du nouveau code reste inconnue. |
| Scikit-learn et MLflow, § 7 | 880 exemples d’entraînement, 220 de validation. Deux runs MLflow en SQLite, deux modèles archivés. | Données synthétiques issues de onze métiers. MLflow Skinny en local et dépendance MLflow complète prévue en CI. |
| FastAPI, § 8 | Vérification de /, /docs, /health, /api/v1/health, /metrics et POST /predict. | Le paquet isolé a servi le modèle sélectionné, contrôlé par SHA-256. Un modèle absent ou altéré est refusé. |
| JMeter, § 10 | 20 utilisateurs, montée en 5 s, 10 itérations. 200 réponses valides, 0 % d’erreurs, P95 de 22 ms au dernier passage et 21 ms au premier. | Serveur local, données de test. Les 60 requêtes complémentaires sur le portail, la santé et le contrat API passent après correction du nom WASL. |
| Azure, § 11–13 | Paquet testé en local. OIDC et contrôles après déploiement définis dans le workflow. | Aucun abonnement, hébergement, droit fédéré ou déploiement Azure vérifié. |
| Prometheus et Grafana, § 14–15 | Collecte toutes les 15 s. Huit requêtes de panneau validées via Grafana. Trois règles vérifiées dans promtool. | Arrêt de l’API de test, alerte réelle après une minute, puis reprise et disparition de l’alerte. Aucun arrêt de la démo principale. |
| Parcours complémentaires | Les tests navigateur ont validé les quatre rôles sur Edge à 1 440 et 390 px, l’export et les entretiens. | Base de recette isolée. Aucun envoi de notification externe. |

La couverture Python porte sur l’API, les migrations, les pipelines et les modules IA. L’entraînement est exclu de la couverture comme dans le TP. Le frontal est analysé par SonarQube et testé via Playwright, sans mesure de couverture JavaScript.

| Modèle | Exactitude | F1 macro |
|---|---:|---:|
| Régression logistique retenue | 1,0000 | 1,0000 |
| Forêt aléatoire | 0,9591 | 0,9594 |

Le générateur combine trois compétences issues du même métier avec au plus deux compétences d’autres métiers. Cette construction facilite la classification. La validation sert à choisir le modèle. Elle ne mesure pas les performances sur des profils réels. Avant tout usage institutionnel, constituer un jeu de test indépendant, annoté par métier.

## 2. Rejouer la recette locale

Depuis la racine du projet, utiliser PowerShell 7, Python 3.11, Java 17 et Apache JMeter 5.6.3. Sur cette machine, l’environnement existant et JMeter sont déjà prêts. Pour rejouer les contrôles locaux, exécuter uniquement la commande suivante.

```powershell
.\scripts\verify-tp.ps1
```

Sur un nouveau poste, préparer d’abord l’environnement. Adapter le chemin de JMeter si son lanceur est absent du PATH.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\scripts\verify-tp.ps1 -JMeter 'C:\outils\apache-jmeter-5.6.3\bin\jmeter.bat'
```

Le script s’arrête au premier échec. Il exécute Ruff, Black, Pytest, l’entraînement, les contrôles HTTP et le plan JMeter. Il utilise une base temporaire sur le port 8783, coupe son serveur à la fin et conserve les résultats dans un dossier horodaté sous `.local`. Il régénère le modèle local et son empreinte. Les contrôles SonarQube, le navigateur et le déploiement sont distincts.

Pour consulter les runs avec l’installation complète de MLflow, exécuter `.\.venv\Scripts\mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5000`. Les artefacts et la base restent hors Git.

## 3. Activer la chaîne distante une seule fois

1. **GitHub.** Créer ou utiliser un dépôt privé autorisé, rattacher le dépôt local au bon `origin` et vérifier les fichiers avec `git status --short`. Ne jamais versionner les secrets, la base ou les modèles. Examiner le contenu avant tout premier commit.
2. **SonarQube Server.** Créer le projet de clé `wasl` et lui affecter un Quality Gate sur le nouveau code. Définir la référence du nouveau code, la couverture minimale de 80 %, la duplication maximale de 3 %, zéro nouveau bug et zéro nouvelle vulnérabilité. Le contrôle accepte aussi zéro nouvelle anomalie toutes catégories confondues. Vérifier les éventuelles exceptions sur les petites modifications dans la configuration du serveur. Utiliser un serveur HTTPS accessible au runner. Un serveur limité au poste local nécessite un runner dans le même réseau.
3. **Accès SonarQube.** Dans GitHub Actions, définir les secrets `SONAR_HOST_URL` et `SONAR_TOKEN`. Le jeton doit permettre l’analyse et la lecture de la politique du projet. Le contrôle préalable lit les API `qualitygates/get_by_project` et `qualitygates/show`. En cas d’incompatibilité de version ou de droits, il échoue avant le scan. Le scanner attend ensuite le verdict réel de SonarQube.
4. **Azure.** Vérifier le coût et l’abonnement avant création. Préparer une App Service Linux, publication de code, Python 3.11, HTTPS obligatoire. Utiliser une base PostgreSQL dédiée aux essais avec données synthétiques. Dans les paramètres de l’application, définir `SCM_DO_BUILD_DURING_DEPLOYMENT=true`, `COOKIE_SECURE=1`, `DATABASE_URL` au format `postgresql+psycopg://…` avec TLS et `DEMO_PASSWORD` aléatoire d’au moins 20 caractères. Ne jamais réutiliser les comptes initiaux d’une base locale déjà peuplée. Le mot de passe sert au premier peuplement. Le modèle MiniLM facultatif ne fait pas partie du paquet Azure.
5. **Identité fédérée.** Configurer OIDC pour le sujet `repo:PROPRIETAIRE/DEPOT:ref:refs/heads/main`, avec droits limités à l’application cible. Renseigner les secrets GitHub `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` et les variables `AZURE_WEBAPP_NAME`, `AZURE_WEBAPP_URL` (HTTPS sans barre finale). Éviter tout second workflow de déploiement qui contournerait ces contrôles.
6. **Supervision.** Pour observer Azure, copier `monitoring/prometheus.yml` dans `.local/prometheus-azure.yml`, ajouter `scheme: https` au job `wasl` et remplacer `web:8000` par le nom d’hôte Azure réel sans protocole. Définir `$env:PROMETHEUS_CONFIG='./.local/prometheus-azure.yml'` et lancer `docker compose --profile monitoring up -d prometheus grafana`. Vérifier la cible sur le port 9097 et le tableau WASL sur le port 3017. Les règles sont évaluées par Prometheus. Aucun canal externe d’alerte n’est configuré.

## 4. Procédure à chaque modification

Sur une demande de fusion, seuls **quality** et **tests** s’exécutent en parallèle, sans secrets de livraison. Après validation et envoi sur **main**, ou lancement manuel sur cette branche, ouvrir GitHub Actions et suivre ces six jobs.

| Job | Condition de passage |
|---|---|
| quality | Ruff, Black et validation des règles Prometheus réussissent. |
| tests | Pytest atteint au moins 80 % de couverture Python globale, les parcours navigateur et le benchmark s’exécutent. |
| sonarqube | Les deux premiers jobs ont réussi. Les seuils du serveur sont conformes et le Quality Gate est vert. |
| training | MLflow journalise les deux essais. Seul le meilleur modèle à F1 macro ≥ 0,90 est transmis avec son empreinte. |
| performance | JMeter interroge le modèle du paquet. Les 200 requêtes doivent être présentes, les erreurs ≤ 1 % et le P95 ≤ 500 ms. Le second plan contrôle le portail. |
| deploy | Azure reçoit le paquet validé. Les contrôles après déploiement comparent le SHA-256, les routes, la réponse métier et les métriques. |

Télécharger les artefacts `test-reports`, `parcours`, `mlflow-reports`, `trained-model`, `performance-reports` et `application`. Conserver le numéro du run, le SHA du commit et l’URL de l’application. Un échec avant publication bloque la livraison. Un échec après publication marque le run en erreur et nécessite une reprise manuelle. Aucun retour arrière automatique n’est prévu.

## 5. Démonstration des échecs du § 16

Employer un dépôt et une App Service de recette dédiés. Faire une seule modification par commit, observer le premier job en échec et vérifier que le dernier paquet publié reste inchangé. Annuler la modification avant l’essai suivant.

| Expérience | Preuve attendue |
|---|---|
| Import inutilisé, formatage seul, assertion incorrecte | Ruff, Black puis Pytest renvoient chacun un code d’échec. Reproduit localement sur fichiers temporaires. |
| Seuils SonarQube insuffisants ou verdict rouge | Le précontrôle ou le scanner bloque training. Les seuils ont été testés localement. Le verdict distant reste à démontrer. |
| F1 minimal à 1,01 | Le validateur refuse même un score parfait. Refus couvert par Pytest. |
| P95 de 501 ms, 3 erreurs sur 200 ou résultat tronqué | Refus couvert par Pytest. À 500 ms et 2 erreurs sur 200, le validateur accepte. |
| Correction, puis changement d’hyperparamètre | Attendre deux runs distants distincts, contrôler les identifiants MLflow et le modèle servi pour chacun. |
| Arrêt puis reprise, prédictions de plusieurs classes | Vérifier la cible, l’alerte, le retour à la normale et la distribution sur Grafana. Démontré sur la recette locale. |

Les preuves d’exécution locale ne remplacent pas les journaux GitHub Actions, le verdict du serveur SonarQube ou la vérification d’une URL Azure. Ces trois éléments restent à produire.
