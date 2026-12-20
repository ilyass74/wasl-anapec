# API REST

La définition OpenAPI complète est servie par `/openapi.json` et la console par `/docs`. Les routes métier commencent par `/api/v1`. La session est établie avec `POST /auth/login`. Les registres acceptent une limite et un décalage et renvoient le total filtré.

| Route | Usage |
|---|---|
| GET /candidates/{id}/recommendations | Classer les offres ouvertes pour un profil |
| GET /jobs/{id}/candidates | Classer les profils pour une offre autorisée |
| POST /matching/compute | Calculer et archiver l’explication d’un couple |
| GET /matching/{id}/explanation | Relire le résultat archivé |
| POST /matching/{id}/feedback | Consigner l’avis humain |
| GET /jobs/{id}/comparison | Comparer deux profils pour la même offre |
| GET /analytics/overview | Volumes et activité du périmètre connecté |
| GET /report.csv | Export de suivi dans le périmètre du rôle |
| GET /health | Disponibilité de la base et identifiant du moteur |

Les demandes invalides renvoient 422. Les droits insuffisants renvoient 403, les conflits de dépôt 409 et l’expiration de session 401. Les mutations vérifient les droits côté serveur.


## Suivi par offre et entretiens

- GET /api/v1/jobs renvoie le nombre de candidatures de chaque offre dans les espaces professionnels.
- GET /api/v1/applications et GET /api/v1/report.csv acceptent job_id. Le champ counts du registre applique le périmètre de l’utilisateur, la recherche, la ville, la région et l’offre avant le filtre de statut.
- GET /api/v1/applications/{id} inclut history, appointment et location. Les modifications sont visibles dans l’ordre inverse de leur enregistrement. Les dates de réponse sont des heures UTC sans suffixe.
- PATCH /api/v1/applications/{id} reçoit status et, pour programmer un entretien, appointment au format AAAA-MM-JJTHH:MM en heure du Maroc et location (240 caractères maximum). Fournir expected_updated avec la valeur updated reçue à la lecture. Une modification concurrente entraîne une réponse 409. Une erreur de saisie entraîne une réponse 422. Seuls les conseillers et les recruteurs habilités peuvent modifier le dossier.
- GET /api/v1/analytics/overview inclut upcoming, les cinq prochains rendez-vous du périmètre courant.

La migration 7 ajoute application_events. Les environnements Python sans base de fuseaux système doivent disposer de tzdata. Les rendez-vous sont internes à WASL. Aucun message externe n’est expédié.
