# Traitements des données

```mermaid
flowchart TD
    F[CSV ou JSON] --> V[Validation du schéma et de la clé source]
    V --> T[Transaction et index des compétences]
    W[Édition via API] --> T
    T --> E[Événement de mise à jour]
    E --> R[Recalcul des couples concernés]
    B[Maintenance] --> E
    B --> Q[Contrôle de complétude et échéances]
    B --> I[Index vectoriel si activé]
```

`python -m pipelines.ingest data/synthetic/import-example.json` importe un profil. Un nouvel import avec le même identifiant source actualise le dossier existant. Le CSV accepte des listes séparées par une barre verticale dans les champs compétences et langues. Une ligne invalide annule la transaction.

`python -m pipelines.maintenance` exécute un passage. L’option `--nightly` traite une première fois au démarrage puis à 02 h UTC. L’exécution conserve les volumes examinés, les offres échues, les sessions expirées et les vecteurs actualisés. Les tentatives sont bornées. Les erreurs techniques restent dans le journal du processus.

Le peuplement initial utilise une graine fixe. Les dates d’activité sont relatives au premier démarrage. Le mode complet contient 1 000 candidats, 300 offres, 50 entreprises, 20 conseillers et 153 compétences distinctes après normalisation. Les tests de volume utilisent une base temporaire.

