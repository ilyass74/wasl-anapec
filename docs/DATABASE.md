# Données et persistance

```mermaid
erDiagram
    USERS ||--o{ SESSIONS : ouvre
    COMPANIES ||--o{ USERS : rattache
    COMPANIES ||--o{ JOBS : publie
    CANDIDATES ||--o{ CAREER_ENTRIES : declare
    CANDIDATES ||--o{ APPLICATIONS : depose
    JOBS ||--o{ APPLICATIONS : recoit
    CANDIDATES ||--o{ MATCHES : participe
    JOBS ||--o{ MATCHES : evalue
    MATCHES ||--o{ FEEDBACK : motive
    SKILLS ||--o{ CANDIDATE_SKILLS : decrit
    SKILLS ||--o{ JOB_REQUIRED_SKILLS : decrit
    JOBS ||--o{ SHORTLISTS : regroupe
```

La paire candidat-offre est unique dans les candidatures et les présélections. Les tableaux de compétences préservent le libellé saisi, tandis que les tables de liaison indexent le concept normalisé dans la transaction d’écriture. Le parcours regroupe expériences, diplômes et certifications datés. Les configurations et explications historisent les versions. Les tables d’import, d’événements et d’exécutions permettent une reprise contrôlée.

Le schéma est versionné par `backend/migrations/runner.py`. Les migrations PostgreSQL prennent un verrou transactionnel. Le mode SQLite active les clés étrangères. Les traitements sémantiques PostgreSQL disposent d’une table de vecteurs de dimension 384 et d’un index HNSW cosinus créés par la maintenance lorsque le modèle est activé.

