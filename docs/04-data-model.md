Nous passons au document 03 : **Architecture technique**.

C'est ici que nous allons donner à l'agent IA une structure logicielle précise, pour éviter qu'il développe une application monolithique difficile à faire évoluer.

Mon choix est de partir sur un projet Python modulaire, avec une architecture en couches. La V1 doit rester simple à déployer, mais prévoir explicitement le remplacement de la source JSON par Grafana Mimir.

# **Document 03 — Technical Architecture**



Draft 0.1

&#x20;14 décembre 2026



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

| Composant               | Technologie                  |
| ----------------------- | ---------------------------- |
| Langage                 | Python 3.13+                 |
| Gestion des dépendances | uv                           |
| Validation des modèles  | Pydantic                     |
| Configuration           | YAML                         |
| Données                 | JSON                         |
| Génération PDF          | HTML/CSS avec WeasyPrint     |
| Graphiques              | Matplotlib                   |
| Stockage objet          | API compatible S3 avec boto3 |
| Tests                   | pytest                       |
| Qualité du code         | Ruff, mypy                   |
| CI/CD                   | GitLab CI                    |
| Conteneurisation        | Docker                       |

Les versions exactes des dépendances seront figées dans le gestionnaire de dépendances.

## 4. Architecture logique

### 4.1 Vue d'ensemble

Le flux applicatif est organisé comme suit :

GitLab CI\
→ Configuration\
→ Data Provider\
→ Normalisation\
→ Validation\
→ Reporting Engine\
→ PDF Renderer\
→ Storage Provider\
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

project/\
├── src/\
│   └── reporting/\
│       ├── application/\
│       ├── config/\
│       ├── providers/\
│       │   ├── json/\
│       │   └── mimir/\
│       ├── domain/\
│       │   ├── models/\
│       │   ├── metrics/\
│       │   └── aggregation/\
│       ├── validation/\
│       ├── reporting/\
│       ├── pdf/\
│       │   ├── templates/\
│       │   ├── styles/\
│       │   └── charts/\
│       ├── storage/\
│       │   └── s3/\
│       └── cli/\
│\
├── config/\
│   ├── programs.yaml\
│   ├── services.yaml\
│   └── report.yaml\
│\
├── data/\
│   └── samples/\
│       └── consumption.json\
│\
├── tests/\
│   ├── unit/\
│   ├── integration/\
│   └── fixtures/\
│\
├── docs/\
├── scripts/\
├── .gitlab-ci.yml\
├── Dockerfile\
├── pyproject.toml\
├── uv.lock\
├── README.md\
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

Le document 03 pose les fondations. Nous allons maintenant définir le contrat de données : c'est un point particulièrement important, car il conditionne la compatibilité entre les données JSON de la V1 et les futures données Mimir.

# **Document 04 — Data Model & Configuration**



Draft 0.1

&#x20;14 décembre 2026



## **1. Principes de conception**

Je recommande de séparer trois niveaux :

1. **Référentiel métier** : quels programmes et workspaces existent ?
2. **Catalogue technique** : quels services et indicateurs voulons-nous mesurer ?
3. **Observations** : quelles valeurs ont été mesurées pendant une période donnée ?

Cette séparation permettra de modifier les programmes, d'ajouter des services et de faire évoluer les métriques sans toucher au moteur de reporting.

## **2. Référentiel des programmes**

Fichier : `config/programs.yaml`

# Program registry

version: 1

programs:

- id: programme-alpha\
  name: "Programme Alpha"\
  description: "Programme de démonstration"

  tenants:
  - id: tenant-a\
    name: "Tenant A"\
    workspaces:
    - id: workspace-a\
      name: "Workspace A"
    - id: workspace-b\
      name: "Workspace B"
  - id: tenant-b\
    name: "Tenant B"\
    workspaces:
    - id: workspace-c\
      name: "Workspace C"
- id: programme-beta\
  name: "Programme Beta"\
  description: "Second programme de démonstration"

  tenants:
  - id: tenant-c\
    name: "Tenant C"\
    workspaces:
    - id: workspace-d\
      name: "Workspace D"

Règles :

- Un programme possède un identifiant unique.
- Un tenant possède un identifiant unique.
- Un workspace doit être rattaché à un programme.
- Un workspace ne peut appartenir qu'à un seul programme dans la V1.
- Les identifiants techniques doivent correspondre aux valeurs présentes dans les données.
- Les noms sont libres et peuvent être modifiés sans changer les identifiants.

## **3. Catalogue des services**

Fichier : `config/services.yaml`

Chaque service définit ses propres indicateurs.

# Service catalog

version: 1

services:

- id: gitlab\
  name: "GitLab"\
  description: "Gestion du code source et CI/CD"

  metrics:
  - id: http_requests\
    name: "Requêtes HTTP"\
    category: functional\
    type: counter\
    unit: requests\
    aggregation: sum\
    description: "Nombre de requêtes HTTP observées"
  - id: cpu_usage\
    name: "Utilisation CPU"\
    category: technical\
    type: gauge\
    unit: cores\
    aggregation: average\
    description: "Consommation moyenne de CPU"
  - id: memory_usage\
    name: "Utilisation mémoire"\
    category: technical\
    type: gauge\
    unit: bytes\
    aggregation: maximum\
    description: "Pic de mémoire utilisée"
- id: nexus\
  name: "Nexus Repository"\
  description: "Gestion des artefacts"

  metrics:
  - id: http_requests\
    name: "Requêtes HTTP"\
    category: functional\
    type: counter\
    unit: requests\
    aggregation: sum
  - id: storage_usage\
    name: "Stockage utilisé"\
    category: technical\
    type: gauge\
    unit: bytes\
    aggregation: last
- id: harbor\
  name: "Harbor"\
  description: "Registre d'images de conteneurs"

  metrics:
  - id: http_requests\
    name: "Requêtes HTTP"\
    category: functional\
    type: counter\
    unit: requests\
    aggregation: sum
  - id: storage_usage\
    name: "Stockage utilisé"\
    category: technical\
    type: gauge\
    unit: bytes\
    aggregation: last

Les métriques présentées sont des exemples de conception, pas des métriques dont nous avons confirmé l'existence dans l'environnement.

Point important : `http_requests` peut exister dans plusieurs services. Son identité complète est donc constituée du couple `service_id + metric_id`.

## **4. Configuration du reporting**

Fichier : `config/report.yaml`

version: 1

report:\
title: "Service Consumption Report"\
language: "fr"\
format: "A4"\
default_period: "previous_calendar_month"

classification:\
enabled: true

```
levels:
  - id: unused
    label: "Non utilisé"
    min: 0
    max: 0

  - id: low
    label: "Faible utilisation"
    min: 1
    max: 100

  - id: regular
    label: "Utilisation régulière"
    min: 101
    max: 1000

  - id: high
    label: "Forte utilisation"
    min: 1001
    max: null
```

storage:\
enabled: true\
provider: "s3"\
bucket: "${S3_BUCKET}"\
prefix: "reports"\
retention_months: 6

output:\
directory: "output/reports"\
filename: "{program_id}*{period_start}*{period_end}.pdf"

Les seuils sont provisoires et servent uniquement à illustrer la configuration. Ils devront être validés avant leur utilisation dans les rapports réels.

La classification devra également être associée à une métrique fonctionnelle pertinente, et non appliquée indistinctement à toutes les métriques.

## **5. Modèle JSON des observations**

Fichier : `data/samples/consumption.json`

Je recommande un modèle basé sur des observations temporelles agrégées par fenêtre.

Cela permet de conserver une granularité exploitable sans imposer au moteur de reporting de manipuler des séries temporelles brutes.

{\
"schema_version": "1.0",\
"dataset": {\
"name": "sample-consumption",\
"description": "Jeu de données fictif pour la V1",\
"generated_at": "2026-12-14T10:00:00Z",\
"period": {\
"start": "2026-11-01T00:00:00Z",\
"end": "2026-12-01T00:00:00Z"\
}\
},\
"observations": [\
{\
"workspace_id": "workspace-a",\
"tenant_id": "tenant-a",\
"service_id": "gitlab",\
"metric_id": "http_requests",\
"window": {\
"start": "2026-11-01T00:00:00Z",\
"end": "2026-11-02T00:00:00Z"\
},\
"value": 1250,\
"unit": "requests",\
"status": "available"\
},\
{\
"workspace_id": "workspace-a",\
"tenant_id": "tenant-a",\
"service_id": "gitlab",\
"metric_id": "cpu_usage",\
"window": {\
"start": "2026-11-01T00:00:00Z",\
"end": "2026-11-02T00:00:00Z"\
},\
"value": 0.45,\
"unit": "cores",\
"status": "available"\
},\
{\
"workspace_id": "workspace-a",\
"tenant_id": "tenant-a",\
"service_id": "nexus",\
"metric_id": "http_requests",\
"window": {\
"start": "2026-11-01T00:00:00Z",\
"end": "2026-11-02T00:00:00Z"\
},\
"value": 0,\
"unit": "requests",\
"status": "available"\
},\
{\
"workspace_id": "workspace-a",\
"tenant_id": "tenant-a",\
"service_id": "harbor",\
"metric_id": "http_requests",\
"window": {\
"start": "2026-11-01T00:00:00Z",\
"end": "2026-11-02T00:00:00Z"\
},\
"value": null,\
"unit": "requests",\
"status": "missing"\
}\
]\
}

### **Pourquoi ce modèle ?**

Il permet de différencier trois situations :

| Situation           | Valeur | Statut      |
| ------------------- | ------ | ----------- |
| Service utilisé     | 1250   | `available` |
| Service non utilisé | 0      | `available` |
| Donnée indisponible | null   | `missing`   |

Le statut `not_applicable` pourra également être utilisé lorsqu'une métrique ne concerne pas un service.

Il faudra aussi prévoir `not_instrumented` pour les métriques qui ne sont pas collectées.

## **6. Règles d'agrégation**

Les règles sont définies par métrique.

| Type    | Agrégation | Exemple                     |
| ------- | ---------- | --------------------------- |
| Counter | `sum`      | Nombre de requêtes          |
| Gauge   | `average`  | CPU moyen                   |
| Gauge   | `maximum`  | Pic mémoire                 |
| Gauge   | `last`     | Dernière mesure de stockage |
| Gauge   | `minimum`  | CPU minimal                 |

Une attention particulière devra être portée aux compteurs : les valeurs fournies dans le JSON représentent des incréments sur chaque fenêtre, et non les valeurs cumulées d'un compteur Prometheus.

Pour une mesure moyenne sur toute la période, le moteur devra utiliser une moyenne pondérée par la durée de couverture des fenêtres lorsque les durées diffèrent.

## **7. Modèle de normalisation interne**

Tous les providers doivent produire le même modèle interne.

Je recommande une structure Python typée, validée avec Pydantic :

```
class MetricObservation:    workspace_id: str    tenant_id: str    service_id: str    metric_id: str    window_start: datetime    window_end: datetime    value: float | None    unit: str    status: ObservationStatus
```

Les champs devront être réellement définis dans des modèles Pydantic avec validations de dates, valeurs et statuts.

Le moteur ne doit pas savoir si les observations proviennent d'un JSON ou de Mimir.

## **8. Relations entre les fichiers**

**programs.yaml**

Référentiel métier

**services.yaml**

Catalogue et définition des indicateurs

**report.yaml**

Paramètres de génération

**Validation et normalisation**

**Modèle de reporting unifié**

## **9. Règles de validation**

La validation doit notamment vérifier :

- Chaque workspace des observations existe dans le référentiel.
- Chaque service existe dans le catalogue.
- Chaque métrique est définie pour le service concerné.
- Le tenant de l'observation correspond au rattachement du workspace.
- Les unités sont cohérentes.
- Les dates de fenêtres sont valides et ne sont pas inversées.
- Les observations ne sont pas dupliquées pour une même fenêtre et une même dimension.
- Les valeurs négatives sont rejetées lorsque la nature de la métrique ne les autorise pas.
- Les statuts et valeurs sont cohérents.

## **10. Évolutivité vers Mimir**

Le futur provider Mimir devra convertir ses résultats en observations conformes au modèle interne.

Il sera notamment responsable :

- De l'exécution des requêtes PromQL.
- De la sélection des labels.
- De la gestion des fenêtres temporelles.
- Du calcul des incréments de compteurs.
- De la normalisation des unités.
- De la signalisation des données manquantes.

Le Reporting Engine ne devra pas contenir de requêtes PromQL.

**Fin du document — Data Model & Configuration**

## **6. Un point d'architecture important**

Je souhaite attirer ton attention sur une décision : le JSON V1 contient des données déjà agrégées par fenêtre temporelle, et non des valeurs Prometheus brutes.

C'est volontaire. Cela permet de développer le moteur PDF indépendamment de Mimir. Le futur provider sera chargé de transformer les résultats PromQL en observations compatibles avec ce contrat.




