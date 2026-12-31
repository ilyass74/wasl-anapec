# WASL · Atelier d’intermédiation

Prototype indépendant de recrutement au Maroc, construit à partir du dossier de cadrage AO n° 13/2026. Les identités, entreprises et candidatures sont fictives. La démonstration fonctionne sur la machine locale.

[Procédure CI/CD et résultats du TP](docs/RECETTE-TP.md) · [Passation et démonstration MLOps](docs/HANDOFF.md) · [Rapport de recette](docs/TEST_REPORT.md)

## Ouvrir la plateforme

Depuis la racine `driss`, dans PowerShell avec Docker Desktop démarré :

```powershell
.\scripts\start.ps1
```

Ouvrir [l’espace de travail](http://127.0.0.1:8765). Sélectionner **Conseiller**, **Recruteur**, **Candidat** ou **Administration** sur la page de connexion. Le formulaire préremplit le compte de démonstration. Mot de passe initial commun : `Atelier-Driss-26`. Les identifiants sont `advisor@demo.local`, `employer@demo.local`, `candidate@demo.local` et `admin@demo.local`.

```powershell
docker compose ps
docker compose logs --tail 60 web
docker compose down
```

Les données PostgreSQL sont conservées à l’arrêt. Pour lancer la variante Python avec SQLite, utiliser `.\scripts\local.ps1`. Pour utiliser le processus Python et PostgreSQL Docker ensemble, utiliser `.\scripts\local.ps1 -Postgres`. Un seul serveur doit écouter sur 8765.

## Déploiement de démonstration

Le pipeline GitHub Actions valide et prépare le paquet sans déploiement automatique. La mise en ligne de démonstration est manuelle et temporaire, via Cloudflare Tunnel. Utiliser uniquement des données fictives.

1. Avant le premier peuplement, créer un fichier `.env` à la racine à partir de `.env.example` (sans écraser un fichier existant). Y définir un `POSTGRES_PASSWORD` local et un `DEMO_PASSWORD` aléatoire d'au moins 20 caractères, différent du mot de passe commun indiqué plus haut. Pour générer chaque secret séparément dans PowerShell, utiliser par exemple `[guid]::NewGuid().ToString('N')`. Ne jamais versionner `.env`, les mots de passe, la base ou les modèles. Une base déjà peuplée conserve les anciens mots de passe : utiliser une base de démonstration neuve ou vérifier que les comptes existants ont des mots de passe sûrs avant toute exposition.
2. Démarrer Docker Desktop, puis lancer depuis la racine :

   ```powershell
   .\scripts\start.ps1
   ```

3. Vérifier que l'application répond sur http://127.0.0.1:8765. Avec `cloudflared` installé, ouvrir un second terminal et lancer :

   ```powershell
   cloudflared tunnel --url http://127.0.0.1:8765
   ```

4. Ouvrir l'URL HTTPS temporaire affichée par Cloudflare. Ne partager le lien et les identifiants qu'avec les personnes autorisées à participer à la démonstration. L'accès est public tant que le tunnel fonctionne ; fermer le tunnel (Ctrl+C) après la démonstration. L'application et le poste local doivent rester actifs pendant toute la session.

## Démonstration

1. Le recruteur publie une offre avec ses missions, ses compétences, sa ville et les conditions du poste.
2. Le candidat renseigne son parcours, consulte les offres recommandées puis transmet sa candidature.
3. Le conseiller ouvre la candidature, vérifie les compétences communes et les écarts, puis consigne son avis.
4. Le recruteur compare deux profils, présélectionne un candidat et indique qu’un entretien est prévu. Le candidat retrouve ce statut dans son suivi.

Le score est une compatibilité calculée. Les critères sans données apparaissent séparément. Toute décision sur une candidature passe par une action humaine.

## Repères techniques

| Répertoire | Contenu |
|---|---|
| frontend | Portails en français, composants d’interface, navigation, formulaires et styles adaptatifs |
| backend | API FastAPI, accès aux données SQLAlchemy, sessions, contrôles d’accès, migrations et tests |
| ai | Prétraitement, encodage local, score hybride et évaluation |
| pipelines | Peuplement reproductible, import de profils et traitements de maintenance |
| data | Catalogue métier synthétique, régions et exemple d’import |
| scripts, infrastructure, monitoring | Démarrage, distribution des dépendances, supervision et mesures |
| docs, tests | Documentation, captures d’écran et parcours Playwright |

Les dépendances principales sont épinglées dans `requirements.txt`. La construction Linux utilise `infrastructure/requirements-linux.lock`. L’API interactive se trouve sous [/docs](http://127.0.0.1:8765/docs).

Voir [le guide utilisateur](docs/USER_GUIDE.md), [les résultats de vérification](docs/TEST_REPORT.md), [l’état de réalisation](docs/IMPLEMENTATION_STATUS.md) et [la correspondance avec le dossier de cadrage](docs/REQUIREMENTS_TRACEABILITY.md).

