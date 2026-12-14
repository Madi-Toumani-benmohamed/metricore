---
title: Functional Specifications
version: 0.1
status: draft
date_created: 2026-12-14
---

# Functional Specifications

## 1. Objectif

Définir les exigences fonctionnelles de l'application de génération de rapports de consommation des services.

L'application doit transformer des données de consommation structurées en rapports PDF organisés par programme.

Elle doit fonctionner indépendamment de la source de données, afin de permettre une évolution ultérieure vers Grafana Mimir.

## 2. Acteurs et utilisation

### 2.1 Utilisateurs

Le système est principalement destiné à être utilisé par les équipes Platform Engineering.

Les directeurs de programme sont les destinataires des rapports.

Il n'existe pas d'interface web applicative.

### 2.2 Mode d'exécution

L'exécution est pilotée par GitLab CI.

L'utilisateur peut définir les paramètres suivants :

| Paramètre | Description | Obligatoire |
|---|---|---|
| REPORT_PERIOD_START | Début de période | Oui |
| REPORT_PERIOD_END | Fin de période | Oui |
| PROGRAM_ID | Identifiant du programme | Non |
| DATA_SOURCE | Source de données | Oui |

Si PROGRAM_ID est absent, tous les programmes configurés sont traités.

Pour la V1, DATA_SOURCE utilise exclusivement les données JSON fictives.

## 3. Gestion des programmes

### 3.1 Référentiel

Les programmes sont définis dans `config/programs.yaml`.

Chaque programme possède :
- Un identifiant unique.
- Un nom.
- Une description facultative.
- Une liste de tenants.
- Une liste de workspaces associés à chaque tenant.

### 3.2 Relations

Un programme peut regrouper plusieurs tenants.

Un tenant peut regrouper plusieurs workspaces.

Un workspace est associé à un programme dans le référentiel métier.

Le moteur doit vérifier :
- L'unicité des identifiants.
- L'existence des workspaces référencés.
- L'absence de rattachement ambigu d'un workspace à plusieurs programmes, sauf si ce cas est explicitement autorisé ultérieurement.

### 3.3 Modification

Les modifications du référentiel sont réalisées directement dans Git.

Aucune modification dynamique depuis l'application n'est nécessaire.

## 4. Catalogue des services

Le catalogue est défini dans `config/services.yaml`.

Chaque service doit disposer des propriétés suivantes :

- `id` : identifiant technique unique.
- `name` : nom lisible.
- `description` : description facultative.
- `metrics` : liste des indicateurs disponibles.

Chaque métrique doit définir :
- Son identifiant.
- Son nom.
- Sa catégorie : functional ou technical.
- Sa source.
- Sa règle d'agrégation.
- Son unité.
- Sa définition ou son expression de calcul.

Les métriques doivent être configurables indépendamment pour chaque service.

Le moteur principal ne doit contenir aucune règle spécifique à un service donné.

## 5. Chargement des données

### 5.1 Source V1

Les données sont chargées depuis un fichier JSON.

Les données sont entièrement fictives et générées pour les besoins du développement et des tests.

Le fichier doit contenir :
- La période couverte.
- Les programmes ou les identifiants de workspaces concernés.
- Les services observés.
- Les métriques mesurées.
- Les valeurs agrégées ou les observations nécessaires aux calculs.

### 5.2 Validation

Le système doit vérifier :
- La validité syntaxique du JSON.
- La conformité au schéma attendu.
- La validité des dates.
- La cohérence des identifiants.
- La cohérence des unités.
- La compatibilité des métriques avec le catalogue des services.

Les erreurs doivent être explicites et exploitables dans les logs GitLab CI.

### 5.3 Données absentes

Le système doit distinguer :
- Une valeur égale à zéro.
- Une donnée absente.
- Une métrique non applicable.
- Une métrique non disponible.

Aucune valeur ne doit être inventée ou remplacée arbitrairement par zéro.

## 6. Traitement et agrégation

### 6.1 Dimensions d'analyse

Les données doivent pouvoir être agrégées selon les dimensions suivantes :

- Programme.
- Tenant.
- Workspace.
- Service.
- Catégorie de métrique.
- Période.

### 6.2 Règles d'agrégation

Les règles d'agrégation sont définies par métrique.

Les opérations possibles comprennent notamment :
- Somme.
- Moyenne.
- Minimum.
- Maximum.
- Dernière valeur connue.
- Comptage.
- Comptage de valeurs distinctes.

Les agrégations doivent respecter la nature de la métrique.

Par exemple :
- Un nombre de requêtes peut être additionné sur une période.
- Une consommation CPU instantanée ne doit pas être additionnée comme un compteur.
- Une mesure de mémoire peut être représentée par une moyenne, un maximum ou une dernière valeur selon le besoin.

### 6.3 Comparaison

Le moteur doit permettre de comparer les services et les workspaces au sein d'un même programme.

Les comparaisons entre périodes sont prévues dans le modèle de données, mais leur affichage dépend de la disponibilité des données historiques.

## 7. Classification de l'utilisation

Les services peuvent être classés selon leur niveau d'activité.

Les catégories envisagées sont :
- Non utilisé.
- Faiblement utilisé.
- Régulièrement utilisé.
- Fortement utilisé.
- Données insuffisantes.

Les seuils doivent être configurables.

Aucun seuil universel ne doit être codé en dur.

La classification ne doit être appliquée qu'aux métriques pour lesquelles une règle pertinente existe.

Une métrique de disponibilité ou de consommation technique ne doit pas être assimilée directement à une mesure d'utilisation fonctionnelle.

## 8. Génération des rapports

### 8.1 Principe

Un PDF indépendant est généré pour chaque programme sélectionné.

Le PDF contient une synthèse du programme et un détail de ses workspaces.

### 8.2 Structure du rapport

#### Page 1 — Couverture
- Nom du programme.
- Période analysée.
- Date de génération.
- Identité visuelle du produit.

#### Page 2 — Synthèse exécutive
- Nombre de workspaces.
- Nombre de services disponibles.
- Services les plus utilisés.
- Services les moins utilisés.
- Principales observations.
- Indicateurs clés.

#### Page 3 — Vue globale des services
- Comparaison de l'activité des services.
- Répartition des niveaux d'utilisation.
- Graphiques comparatifs.

#### Page 4 — Consommation technique
- CPU.
- Mémoire.
- Stockage.
- Autres métriques disponibles.
- Identification des consommations significatives.

#### Pages suivantes — Détail des workspaces
Pour chaque workspace :
- Nom du workspace.
- Tenant associé.
- Services disponibles.
- Indicateurs fonctionnels.
- Indicateurs techniques.
- Données indisponibles.
- Éventuelles observations.

#### Dernière page — Méthodologie
- Période analysée.
- Définitions des indicateurs.
- Règles d'agrégation.
- Limites des données.
- Date de génération.

La pagination doit être dynamique selon le nombre de workspaces et de services.

### 8.3 Présentation

Les rapports doivent être :
- Professionnels.
- Lisibles par un public non technique.
- Visuellement cohérents.
- Adaptés à une impression A4.
- Compréhensibles sans accès à Grafana.

Les graphiques doivent apporter une information utile et ne pas être uniquement décoratifs.

## 9. Stockage des rapports

Les rapports sont stockés dans un bucket S3.

Une organisation logique est recommandée :

`reports/{program_id}/{year}/{month}/report.pdf`

Le nom des fichiers doit permettre d'identifier le programme et la période.

Le stockage doit permettre :
- L'écriture des rapports.
- La récupération des rapports.
- La conservation minimale de six mois.
- La gestion des erreurs d'upload.

L'envoi des rapports par email n'est pas pris en charge.

## 10. Pipeline GitLab CI

La pipeline doit permettre de déclencher les étapes suivantes :

1. Vérification de l'environnement.
2. Validation des fichiers YAML.
3. Validation des données JSON.
4. Chargement des configurations.
5. Traitement des données.
6. Agrégation des indicateurs.
7. Génération des PDF.
8. Validation de l'existence et de l'intégrité des PDF.
9. Upload vers S3.

Les secrets et identifiants S3 doivent être fournis via les variables protégées de GitLab CI.

Les rapports générés peuvent également être conservés comme artefacts de pipeline.

## 11. Gestion des erreurs

Les erreurs doivent être explicites et provoquer un échec de pipeline lorsqu'elles empêchent de produire un rapport fiable.

Cas à gérer :
- Configuration YAML invalide.
- JSON invalide.
- Programme inconnu.
- Workspace inconnu.
- Service non référencé.
- Métrique inconnue.
- Données insuffisantes.
- Erreur de génération PDF.
- Erreur de connexion S3.
- Échec de transfert S3.

Une donnée manquante non bloquante doit être signalée dans le rapport plutôt que provoquer systématiquement un échec.

## 12. Critères d'acceptation fonctionnels

La V1 doit satisfaire les tests suivants :

1. Générer un PDF pour un programme donné.
2. Générer les PDF de tous les programmes.
3. Produire un rapport contenant plusieurs tenants et workspaces.
4. Afficher plusieurs services par workspace.
5. Calculer correctement les indicateurs fonctionnels.
6. Calculer correctement les indicateurs techniques.
7. Distinguer zéro, absence et non-applicabilité.
8. Gérer des périodes personnalisées.
9. Signaler les données insuffisantes.
10. Générer un PDF valide et lisible.
11. Déposer les rapports dans S3.
12. Échouer proprement en cas de configuration invalide.

---

**Fin du document — Functional Specifications**
