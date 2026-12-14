---
title: Technical Architecture
version: 0.1
status: draft
date_created: 2026-12-14
---

# Technical Architecture

## 1. Objectif

Définir l'architecture logicielle de l'application de génération de rapports PDF.

L'architecture doit permettre de :
- Charger des données de consommation depuis différentes sources.
- Normaliser les données dans un modèle commun.
- Calculer les indicateurs par programme, workspace et service.
- Générer des rapports PDF professionnels.
- Stocker les rapports dans un espace S3.
- Exécuter l'ensemble depuis GitLab CI.

La V1 utilise exclusivement des données JSON fictives.

L'architecture doit anticiper une future intégration de Grafana Mimir sans imposer de dépendance à cette infrastructure.

## 2. Principes architecturaux

### 2.1 Séparation des responsabilités

Les responsabilités suivantes doivent être indépendantes :

1. Configuration.
2. Acquisition des données.
3. Validation et normalisation.
4. Calcul des indicateurs.
5. Agrégation métier.
6. Génération des rapports.
7. Stockage.
8. Orchestration.

### 2.2 Indépendance des sources

Le moteur de reporting ne doit pas connaître les détails techniques des systèmes qui produisent les métriques.

Les sources de données doivent implémenter un contrat commun.

La source JSON est l'implémentation initiale.

Une source Mimir pourra être ajoutée ultérieurement.

### 2.3 Configuration externalisée

Les programmes, services, indicateurs et paramètres de reporting doivent être configurables sans modification du code métier.

### 2.4 Reproductibilité

Une génération doit pouvoir être reproduite à partir :
- Des données d'entrée.
- Des configurations utilisées.
- De la période demandée.
- De la version du moteur de reporting.

## 3. Stack technique proposée

| Composant | Technologie |
|---|---|
| Langage | Python 3.13+ |
| Gestion des dépendances | uv |
| Validation des modèles | Pydantic |
| Configuration | YAML |
| Données | JSON |
| Génération PDF | HTML/CSS avec WeasyPrint |
| Graphiques | Matplotlib |
| Stockage objet | API compatible S3 avec boto3 |
| Tests | pytest |
| Qualité du code | Ruff, mypy |
| CI/CD | GitLab CI |
| Conteneurisation | Docker |

Les versions exactes des dépendances seront figées dans le gestionnaire de dépendances.

## 4. Architecture logique

### 4.1 Vue d'ensemble

Le flux applicatif est organisé comme suit :

GitLab CI
→ Configuration
→ Data Provider
→ Normalisation
→ Validation
→ Reporting Engine
→ PDF Renderer
→ Storage Provider
→ S3

### 4.2 Composants

#### Configuration Manager

Responsabilités :
- Charger les fichiers YAML.
- Valider les configurations.
- Fournir les référentiels aux autres composants.
- Vérifier les références croisées.

Fichiers concernés :
- programs.yaml
- services.yaml
- report.yaml

#### Data Provider

Responsabilités :
- Charger les données depuis une source.
- Fournir les observations au moteur.
- Garantir une interface commune entre les différentes sources.

Implémentation V1 :
- JSON Data Provider.

Évolution :
- Mimir Data Provider.

#### Data Normalizer

Responsabilités :
- Transformer les données entrantes vers le modèle interne.
- Uniformiser les unités.
- Uniformiser les identifiants.
- Préparer les observations pour les calculs.

#### Validation Engine

Responsabilités :
- Vérifier la cohérence des données.
- Détecter les métriques inconnues.
- Identifier les données absentes.
- Signaler les incohérences.
- Distinguer les erreurs bloquantes des avertissements.

#### Reporting Engine

Responsabilités :
- Agréger les métriques.
- Calculer les indicateurs.
- Classifier les niveaux d'utilisation lorsque les règles existent.
- Construire les données de synthèse par programme.
- Préparer les données détaillées par workspace.

Ce composant ne doit contenir aucune logique de rendu PDF.

#### PDF Renderer

Responsabilités :
- Construire les pages du rapport.
- Générer les graphiques.
- Appliquer l'identité visuelle.
- Gérer la pagination.
- Produire le fichier PDF final.

Le rendu repose sur des templates HTML/CSS.

#### Storage Provider

Responsabilités :
- Stocker les rapports.
- Construire les clés d'objets.
- Vérifier les transferts.
- Permettre une récupération ultérieure.

Implémentation :
- S3 Storage Provider.

#### Application Orchestrator

Responsabilités :
- Coordonner les composants.
- Gérer le cycle de génération.
- Traiter un ou plusieurs programmes.
- Journaliser les étapes.
- Retourner un code de sortie adapté à GitLab CI.

## 5. Architecture des sources de données

### 5.1 Contrat commun

Chaque source doit exposer une interface permettant de récupérer les observations correspondant à une période donnée.

Conceptuellement :

DataProvider:
- load_data(period_start, period_end)
- validate_source()
- get_source_metadata()

### 5.2 JSON Provider

Le JSON Provider :
- Lit le fichier configuré.
- Vérifie son accessibilité.
- Valide son contenu.
- Retourne les données selon le modèle interne.

Il ne réalise aucun calcul métier.

### 5.3 Mimir Provider futur

Le Mimir Provider devra :
- Interroger l'API compatible Prometheus de Mimir.
- Exécuter des requêtes PromQL.
- Filtrer par workspace et service.
- Récupérer les observations sur une période.
- Respecter les règles d'authentification.
- Gérer les erreurs et limites d'API.

Il devra retourner les mêmes objets normalisés que le JSON Provider.

## 6. Architecture des services et métriques

Chaque service est défini dans le catalogue YAML.

Chaque métrique possède :
- Un identifiant.
- Une catégorie.
- Une unité.
- Une source.
- Une méthode d'agrégation.
- Une définition de calcul.

Le moteur interprète ces définitions.

Les calculs génériques sont réalisés par le moteur.

Les cas particuliers doivent être isolés dans des stratégies ou fonctions de calcul spécifiques, référencées explicitement dans la configuration.

Il est interdit d'exécuter du code Python arbitraire directement depuis un fichier YAML.

## 7. Architecture du moteur de reporting

Le moteur doit construire une structure de données indépendante du rendu.

Cette structure contient notamment :
- Les métadonnées du rapport.
- Le programme concerné.
- La période.
- Les indicateurs consolidés.
- Les résultats par service.
- Les résultats par workspace.
- Les avertissements.
- Les informations de qualité des données.

Le PDF Renderer consomme cette structure sans accéder directement aux fichiers JSON ou aux configurations.

## 8. Architecture PDF

Le moteur PDF utilise :
- Des templates HTML.
- Des feuilles de style CSS.
- Des graphiques générés séparément.
- Un moteur de rendu PDF.

Les composants de présentation doivent être réutilisables.

La pagination doit être dynamique.

Le rendu doit être compatible avec le format A4.

Le moteur doit intégrer les informations de période, de programme et de version du rapport.

## 9. Architecture du stockage

Le stockage repose sur un provider indépendant du moteur métier.

L'implémentation S3 doit permettre :
- L'upload.
- La vérification de l'existence de l'objet.
- La construction d'une clé déterministe.
- La gestion des erreurs réseau.
- La configuration du bucket et du préfixe.

Les identifiants S3 sont fournis par des variables d'environnement.

Aucun secret ne doit être présent dans le dépôt Git.

## 10. Structure du projet

Proposition d'arborescence :

project/
├── src/
│   └── reporting/
│       ├── application/
│       ├── config/
│       ├── providers/
│       │   ├── json/
│       │   └── mimir/
│       ├── domain/
│       │   ├── models/
│       │   ├── metrics/
│       │   └── aggregation/
│       ├── validation/
│       ├── reporting/
│       ├── pdf/
│       │   ├── templates/
│       │   ├── styles/
│       │   └── charts/
│       ├── storage/
│       │   └── s3/
│       └── cli/
│
├── config/
│   ├── programs.yaml
│   ├── services.yaml
│   └── report.yaml
│
├── data/
│   └── samples/
│       └── consumption.json
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
│
├── docs/
├── scripts/
├── .gitlab-ci.yml
├── Dockerfile
├── pyproject.toml
├── uv.lock
├── README.md
└── AGENTS.md

## 11. Orchestration GitLab CI

La génération doit être déclenchée depuis GitLab CI.

Les paramètres sont transmis via les variables de pipeline.

Étapes recommandées :

1. Installation des dépendances.
2. Vérification du code.
3. Validation des configurations.
4. Validation des données.
5. Exécution du moteur de reporting.
6. Génération des PDF.
7. Vérification des fichiers.
8. Upload S3.
9. Publication des artefacts GitLab.

La pipeline doit permettre de sélectionner :
- Un programme ou tous les programmes.
- Une date de début.
- Une date de fin.
- Une source de données.

## 12. Gestion des logs et des erreurs

Les logs doivent être structurés et exploitables dans GitLab CI.

Chaque génération doit disposer d'un identifiant d'exécution.

Les logs doivent permettre d'identifier :
- Le programme traité.
- La période.
- Le nombre de workspaces.
- Le nombre de services.
- Le nombre de métriques.
- Les avertissements.
- Les erreurs.
- Le statut final.

Aucune donnée sensible ne doit apparaître dans les logs.

## 13. Sécurité

Les exigences suivantes sont obligatoires :

- Aucun secret dans le code ou les fichiers de configuration versionnés.
- Utilisation de variables protégées GitLab.
- Permissions S3 limitées au bucket et aux opérations nécessaires.
- Validation des chemins de fichiers.
- Protection contre les traversées de répertoires.
- Validation des fichiers entrants.
- Versions de dépendances maîtrisées.
- Image Docker construite de manière reproductible.

## 14. Évolutivité

L'architecture doit permettre l'ajout futur de :
- Grafana Mimir.
- Autres sources de métriques.
- Nouveaux services.
- Nouvelles familles d'indicateurs.
- Comparaisons historiques.
- Nouvelles présentations PDF.

L'ajout d'un provider ne doit pas nécessiter de modification du moteur d'agrégation ou du moteur PDF lorsque le contrat de données reste respecté.

## 15. Décisions techniques à confirmer

Les éléments suivants restent à valider avant implémentation :

- Version Python exacte.
- Choix définitif du moteur HTML vers PDF.
- Version et distribution du stockage S3.
- Format exact des observations JSON.
- Niveau de granularité temporelle des données.
- Stratégie de gestion des versions de configuration.
- Politique de conservation des données sources.

---

**Fin du document — Technical Architecture**
