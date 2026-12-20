# Rapport de vérification · 18 décembre 2026

Archive de la recette initiale. Voir la [recette CI/CD du 20 décembre](RECETTE-TP.md) pour les mesures actuelles.

## Parcours métier

Les onze tests Pytest ont réussi en mode lexical et en mode MiniLM. Elle couvre l’inscription, la publication, le classement dans les deux sens, la variation du score après modification des compétences, la conservation du résultat antérieur, la candidature unique, le changement de statut, l’avis conseiller, les configurations versionnées et l’isolement entre entreprises. Elle contrôle aussi les entrées incomplètes, la négation, les alias multilingues, l’import rejouable et l’affectation administrative. Le test du CV vérifie le rejet d’un fichier invalide. Le client de test Starlette signale une dépréciation AnyIO.

`tests/browser.py` a exécuté deux parcours sur Edge, en 1440 × 960 et 390 × 844. Chaque parcours traverse les quatre rôles et vérifie la publication, l’inscription, le parcours professionnel, la comparaison, la présélection, la sauvegarde, la confirmation d’une candidature et la mise à jour de son statut. Les pages visitées ont également été contrôlées pour le débordement horizontal du document et les erreurs JavaScript.

Le premier examen visuel a révélé qu’un tableau mobile pouvait être trop large alors même que la page respectait sa largeur. Les registres étroits présentent désormais le statut, la ville et les autres champs sous le nom du dossier. Des écrans d’accueil distincts donnent la priorité au travail de chaque rôle. Les captures sont disponibles dans [screenshots](screenshots).

## Données et modèle

| Méthode | Rappel à 3 | NDCG à 3 | MRR |
|---|---:|---:|---:|
| Mots-clés | 0,750 | 0,708 | 0,727 |
| TF-IDF | 0,750 | 0,750 | 0,787 |
| Hybride lexical | 1,000 | 0,939 | 0,917 |
| MiniLM seul | 0,917 | 0,886 | 0,889 |
| Hybride MiniLM | 0,833 | 0,803 | 0,826 |

Douze requêtes fictives et onze offres composent ce diagnostic. Un résultat est annoté pertinent par requête. Le classement lexical hybride y obtient le meilleur NDCG. La taille du jeu et son vocabulaire construit limitent toute généralisation à des CV et offres réels. Les temps incluent des effets de cache et dépendent de l’ordre des méthodes.

Le benchmark de volume a généré 1 000 candidats, 300 offres, 50 sociétés, 20 conseillers et 153 compétences normalisées. Le classement lexical d’une offre sur les mille profils a pris 2,45 secondes sur ce poste, avec SQLite temporaire. Le [rapport de volume](benchmark-volume.json), la [mesure lexicale](evaluation-lexicale.json) et la [mesure multilingue](evaluation-minilm.json) conservent les valeurs observées.

## Persistance et indexation

La démonstration PostgreSQL contient 90 profils et 32 offres. L’extension pgvector répond en version 0.8.1. Le premier passage sémantique a écrit 122 vecteurs de dimension 384. Le deuxième a examiné les mêmes 122 dossiers et écrit zéro vecteur. Sept dossiers examinés avaient une ville ou une liste de compétences incomplète. Les quatre comptes de démonstration ont pu se connecter, consulter leurs volumes respectifs et fermer leur session.

Les essais navigateur ont utilisé une base dédiée pour les mutations. Les contrôles sur PostgreSQL ont porté sur les comptes de démonstration, la santé du service, le stockage des vecteurs, l’idempotence de l’index et la lecture des parcours. La charge concurrente, la reprise après perte d’un hôte et la disponibilité sur une période contractuelle restent à mesurer.


## Contrôle final sous Docker Compose

La commande PowerShell de démarrage a lancé PostgreSQL, le service web et la maintenance. Après un essai ayant dépassé le délai du navigateur au premier calcul, le serveur initialise désormais MiniLM avant de déclarer le service disponible. Le contrôle suivant a réussi sur les quatre espaces aux deux largeurs. La route de santé identifie le modèle minilm-multilingue-2c4055b120. Le dossier de captures comprend 22 vues sur ordinateur et 22 sur mobile. La maintenance du conteneur a terminé son premier passage.

## Vérification complémentaire du 18 décembre

Les onze tests passent avec chacun des deux moteurs. Les deux ajouts contrôlent la sélection des jobs, le suivi d’un dépôt existant et le périmètre d’export. Le parcours complémentaire tests/register.py a téléchargé le CSV des entretiens, vérifié toutes les lignes et retrouvé le filtre après ouverture du dossier, sur ordinateur et mobile.

La validation locale de la configuration Prometheus a reconnu deux règles. La cible de collecte répond avec l’état up. La démonstration Git a détecté une modification de frontend/style.css dans un dépôt temporaire et sélectionné browser et delivery. Les jobs GitHub hébergés restent à exécuter.

JMeter 5.6.3 a envoyé 60 requêtes sur le serveur isolé du port 8766, avec quatre utilisateurs et cinq itérations. Zéro erreur. P95 observés : santé 30 ms, portail 30 ms, OpenAPI 135 ms. Le plan ne sollicite pas le calcul de recommandation. Les mesures brutes figurent dans tp4.jtl et le résumé dans tp4.json.
