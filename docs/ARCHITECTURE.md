# Architecture locale

L’interface et l’API partagent une origine HTTP. Le serveur distribue les modules JavaScript directement, ce qui évite un processus Node permanent sur la machine de démonstration. La navigation et la présentation résident dans le navigateur. Les droits, les calculs et les transactions résident dans l’API.

```mermaid
flowchart LR
    C[Candidat] --> WEB[Portails web]
    R[Recruteur] --> WEB
    A[Conseiller et administration] --> WEB
    WEB --> API[FastAPI et session]
    API --> M[Moteur de rapprochement CPU]
    API --> DB[(PostgreSQL)]
    M --> DB
    API --> E[Événement transactionnel]
    E --> M
    N[Maintenance nocturne] --> DB
    N --> E
    P[Prometheus facultatif] --> API
```

L’empreinte du résultat tient compte du couple, de la version et des composantes. Une consultation ancienne conserve son calcul. Les traitements différés reprennent les événements encore en attente après un redémarrage. Le déploiement de référence utilise un processus applicatif et un ordonnanceur.

