# État de réalisation et reprise

L’atelier couvre l’inscription, les dossiers candidats, les expériences et diplômes, l’extraction de CV texte, les fiches employeurs, la publication des offres, les recommandations dans les deux sens, l’explication, la comparaison, les présélections, les candidatures, les avis et les exports. L’administration dispose de la gestion des affectations, des pondérations et du journal de maintenance.

Les décisions d’architecture privilégient un service Python, des modules JavaScript natifs, PostgreSQL, des événements transactionnels et un ordonnanceur léger. Cette organisation limite le nombre de processus permanents sur le poste CPU. SQLite sert à la recette isolée. Le frontal est rédigé en français.

## Écarts à reprendre

- Le périmètre conseiller couvre le jeu de démonstration. Les agences, délégations régionales et habilitations de niveau central demandent une modélisation institutionnelle.
- Les référentiels métiers sont synthétiques. Les imports administrables de catalogues externes et les correspondances ESCO/ROME restent à réaliser.
- L’interface arabe RTL et anglaise, les notifications asynchrones vers les usagers et la gestion complète des échéances de conservation restent à réaliser. Le statut de candidature est consultable par le candidat.
- L’import hors ligne traite les profils CSV/JSON. Les offres et comptes utilisent les routes REST. L’intégration des flux tiers nécessitera leurs schémas et contrats.
- Les résultats sont classés par calcul exact sur la population autorisée. L’index HNSW est alimenté en mode sémantique. Son exploitation comme présélection pour de très grands volumes demande une étude de rappel.
- Le benchmark synthétique et les parcours navigateur n’établissent pas la pertinence terrain, l’équité, la réduction des délais ou une disponibilité de 99,5 %. Une revue d’accessibilité avec technologies d’assistance et des essais sur appareils physiques restent nécessaires.
- La collecte Prometheus et la syntaxe des deux règles ont été vérifiées. Les tableaux de bord Grafana, la notification d’alertes et le suivi MLflow restent à qualifier. L’apprentissage supervisé dépend de jugements de pertinence indépendants.

Les commandes de reprise et les comptes se trouvent dans le README. Les mesures observées figurent dans TEST_REPORT et dans les fichiers JSON du dossier docs.

