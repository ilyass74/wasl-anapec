# Installation locale

Depuis Windows avec Docker Desktop et Compose v2, ouvrir PowerShell dans `C:\Users\HP\Documents\driss` puis lancer `.\scripts\start.ps1`. Le script initialise un secret PostgreSQL dans un fichier local ignoré par Git, construit l’image, lance les services et attend leurs contrôles de santé. Les images et paquets demandent une connexion lors de la première installation. La base et l’inférence fonctionnent localement.

```mermaid
flowchart LR
    N[Navigateur] -->|boucle locale 8765| W[Portails et API]
    W --> P[(PostgreSQL 17 et pgvector)]
    T[Maintenance nocturne] --> P
    W --> V[Poids MiniLM locaux si activés]
    T --> V
    O[Prometheus facultatif] --> W
    G[Grafana facultatif] --> O
```

| Service | Adresse locale ou commande |
|---|---|
| Portails | http://127.0.0.1:8765 |
| OpenAPI | http://127.0.0.1:8765/docs |
| Santé | http://127.0.0.1:8765/api/v1/health |
| Mesures Prometheus | http://127.0.0.1:8765/metrics |
| Base PostgreSQL | 127.0.0.1:55437, base ematching |
| Arrêt conservant les données | `docker compose down` |

Le premier peuplement est déterminant. Pour une nouvelle installation avec la volumétrie complète, lancer `.\scripts\start.ps1 -Full` avant la création du fichier .env et du volume. Un démarrage suivant conserve les dossiers de la base existante.

La variable `MATCH_ENCODER=minilm` dans .env sélectionne MiniLM pour la construction et l’exécution. Les fichiers vérifiés du modèle doivent exister dans `.local/minilm`. Les obtenir avec `python scripts/model.py` avant le démarrage. La valeur `lexical` sélectionne le moteur sans poids téléchargés.

Pour les tests Python, installer `requirements-dev.txt` dans un environnement virtuel. Le test navigateur utilise Edge et une base de recette distincte sur le port 8766. Lancer le serveur de recette avec `DATABASE_URL` pointant vers une base SQLite dédiée puis exécuter `python tests/browser.py`. Ce test crée des comptes, des offres et des candidatures de recette.

Les services supplémentaires sont définis par `docker compose --profile monitoring up -d` et `docker compose --profile experiments up -d`. Grafana utilise le port 3017 et Prometheus le port 9097. Le mot de passe initial Grafana provient du secret local configuré dans .env. Les profils sont indépendants du parcours de démonstration.


Le script réutilise une image applicative existante. Après un changement de dépendances ou de mode d’encodage, reconstruire avec `.\scripts\start.ps1 -Rebuild`. Les sources du dossier de travail sont montées en lecture seule dans les services locaux. Les modifications Python prennent effet après `docker compose restart web maintenance`.
