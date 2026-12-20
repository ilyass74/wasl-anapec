# Sécurité et gouvernance

```mermaid
sequenceDiagram
    actor U as Utilisateur
    participant A as API
    participant D as Base
    U->>A: Adresse et mot de passe
    A->>D: Vérification scrypt avec sel
    A-->>U: Cookie HttpOnly SameSite Strict
    U->>A: Accès à un dossier
    A->>D: Contrôle de session, rôle et ressource
    A-->>U: Données autorisées
```

Les sessions expirent après huit heures. La base conserve l’empreinte du jeton. Les accès recruteurs sont rattachés à l’entreprise de l’offre. Le candidat accède à son propre dossier. Les accès de démonstration sont destinés au poste local et les ports publiés sont liés à l’interface de boucle locale. Le mécanisme de limitation des connexions est propre au processus. En environnement TLS, activer `COOKIE_SECURE=1`.

L’import de CV lit un PDF de 2 Mo au plus, limité à dix pages. L’utilisateur valide le texte avant son enregistrement. Les poids de modèle peuvent être téléchargés séparément. L’inférence ne transmet aucun CV. L’export CSV protège les champs textuels susceptibles d’être interprétés comme des formules.

Un déploiement institutionnel demanderait une revue indépendante de la loi 09-08, des formalités CNDP, des habilitations d’agence, des durées de conservation, des droits des personnes, de l’analyse des biais et de la gestion des incidents. L’atelier ne constitue pas une certification. Les journaux et dossiers de démonstration persistent dans le volume local.

