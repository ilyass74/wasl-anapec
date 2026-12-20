# Calcul du rapprochement

Les poids initiaux sont de 30 % pour le texte, 30 % pour les compétences, 15 % pour l’expérience, 10 % pour la formation, 10 % pour la localisation et 5 % pour les langues. Ils sont expérimentaux.

```mermaid
flowchart LR
    P[Profil professionnel] --> V[Encodage local]
    O[Offre] --> V
    V --> S[Similarité cosinus]
    P --> B[Comparaison des critères déclarés]
    O --> B
    S --> T[Pondération versionnée]
    B --> T
    T --> X[Explication et empreinte persistées]
    X --> H[Examen humain]
```

Le mode lexical utilise des n-grammes de caractères et une projection par hachage. Le mode MiniLM utilise l’export ONNX quantifié multilingue, une moyenne des représentations de tokens et une normalisation L2 sur CPU. Les vecteurs fréquemment demandés sont mis en cache par texte. Le profil vectorisé reprend le métier, les compétences déclarées et les compétences reconnues dans le parcours. Le texte libre intégral du CV, le nom du compte et l’adresse électronique restent en dehors du vecteur.

Chaque composante connue est exprimée entre 0 et 1. Le score global vaut 100 fois la somme des produits poids × composante, divisée par la somme des poids évaluables. Un profil sans données évaluables reçoit un score nul au sens SQL. Le poids documenté mesure la part des critères évalués. Deux scores identiques avec des couvertures différentes méritent une lecture distincte.

Les compétences manquantes indiquent des éléments à vérifier avec la personne. Les compétences complémentaires sont affichées comme préférences. La ville représente une préférence simple et la durée d’expérience un rapport plafonné. La décision reste consignée séparément du calcul. Le petit lexique d’alias français, anglais et arabe et les règles de négation ont une couverture limitée.

