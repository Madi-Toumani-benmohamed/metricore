---
title: Product Vision
version: 0.1
status: draft
date_created: 2026-12-14
---

# Product Vision — Service Consumption Reporting

## 1. Présentation du projet

Le projet consiste à développer une application permettant de générer des rapports PDF présentant la consommation et l'utilisation des services mis à disposition dans une plateforme Kubernetes multi-tenant.

L'objectif est de fournir aux directeurs de programme une vision claire, synthétique et exploitable de l'utilisation des services disponibles dans leurs différents workspaces.

Les rapports doivent permettre d'identifier :
- Les services fortement utilisés.
- Les services faiblement utilisés.
- Les services apparemment inutilisés.
- Les ressources techniques consommées par les services.
- Les différences de consommation entre les workspaces.
- Les tendances d'évolution dans le temps.

Le résultat attendu est un document PDF professionnel, compréhensible par un public non technique, tout en conservant suffisamment de détails pour permettre une analyse approfondie.

## 2. Contexte technique et organisationnel

La plateforme repose sur Kubernetes et suit une architecture standardisée de déploiement GitOps.

Les concepts métier et techniques sont organisés comme suit :

- Un tenant regroupe plusieurs workspaces.
- Un workspace correspond à un namespace Kubernetes.
- Chaque workspace dispose d'un ensemble standardisé de services.
- Un programme peut regrouper plusieurs workspaces, éventuellement issus de tenants différents.

Les services disponibles comprennent notamment GitLab, Nexus et Harbor.

L'observabilité existante repose sur Grafana, Loki et Grafana Mimir.

Les métriques possèdent notamment les labels suivants :
- `workspace_label`
- `service`
- `app`
- `namespace`
- `ingress`

Le projet ne vise pas à remplacer l'infrastructure d'observabilité existante. Il constitue une couche complémentaire dédiée à l'analyse et à la restitution des données.

## 3. Objectifs

### Objectif principal

Automatiser la production de rapports PDF de consommation des services, organisés par programme.

### Objectifs secondaires

- Centraliser la définition des programmes et leurs workspaces.
- Disposer d'un catalogue de services extensible.
- Définir des indicateurs adaptés à chaque service.
- Séparer l'utilisation fonctionnelle de la consommation technique.
- Produire des synthèses consolidées et des détails par workspace.
- Archiver les rapports dans un stockage S3.
- Permettre la reproduction d'un rapport pour une période donnée.

## 4. Public cible

Les principaux destinataires sont les directeurs de programme.

Le rapport doit être compréhensible sans connaissance approfondie de Kubernetes, Prometheus ou Grafana.

Les informations techniques doivent être présentées de manière synthétique et contextualisée.

## 5. Périmètre de la V1

La première version doit être autonome et fonctionner sans connexion à l'infrastructure Grafana/Mimir.

### Fonctionnalités incluses

- Lecture d'un fichier JSON contenant des données fictives.
- Chargement d'un référentiel de programmes défini en YAML.
- Chargement d'un catalogue de services défini en YAML.
- Validation des configurations et des données.
- Agrégation des données par programme, workspace et service.
- Calcul des indicateurs.
- Génération d'un PDF par programme.
- Stockage des rapports dans S3.
- Exécution depuis une pipeline GitLab CI.
- Possibilité de choisir le programme et la période du rapport.

### Évolutions hors V1

- Connexion directe à Grafana Mimir.
- Collecte automatique des métriques réelles.
- Interface web d'administration.
- Envoi automatique d'emails.
- Authentification applicative propre à une interface web.
- Analyse prédictive ou recommandations basées sur l'IA.

## 6. Principes fonctionnels

### 6.1 Organisation métier

Les programmes et leurs workspaces sont définis dans un référentiel YAML versionné dans Git.

Un programme peut regrouper plusieurs workspaces et tenants.

### 6.2 Catalogue des services

Chaque service possède une définition indépendante.

Cette définition précise notamment :
- Son identifiant.
- Son nom.
- Les catégories de métriques disponibles.
- Les sources de données.
- Les règles d'agrégation.
- Les éventuels paramètres spécifiques.

L'ajout d'un service ne doit pas nécessiter de modifier le moteur principal de reporting.

### 6.3 Indicateurs

Le modèle de reporting doit permettre de distinguer :

- L'utilisation fonctionnelle : activité HTTP, appels API, opérations, utilisateurs actifs lorsque ces données sont disponibles.
- La consommation technique : CPU, mémoire, stockage et autres ressources pertinentes.

Ces deux dimensions ne doivent pas être fusionnées artificiellement.

### 6.4 Gestion des données

Trois situations doivent être distinguées :
- Consommation mesurée égale à zéro.
- Donnée indisponible.
- Métrique non instrumentée ou non applicable.

Une absence de donnée ne doit jamais être interprétée comme une absence d'utilisation.

## 7. Périodes de reporting

La période par défaut correspond à un mois calendaire complet.

Les dates de début et de fin doivent rester configurables.

Le moteur doit prendre en charge les périodes personnalisées et les années bissextiles.

## 8. Production et distribution

Le déclenchement des générations s'effectue depuis GitLab CI.

La génération est manuelle dans la V1.

Un rapport PDF est produit pour chaque programme sélectionné.

Les fichiers sont stockés dans un espace S3.

La distribution des rapports reste une action humaine : téléchargement depuis le stockage et envoi par email.

Aucun composant d'envoi automatique d'email ne doit être développé.

## 9. Conservation

Les rapports PDF doivent être conservés pendant une durée minimale de six mois.

La politique de conservation doit être configurable au niveau du stockage S3.

## 10. Principes architecturaux

L'application doit respecter les principes suivants :

- Séparation entre collecte, normalisation, calcul et génération PDF.
- Configuration métier externalisée.
- Architecture modulaire.
- Sources de données interchangeables.
- Indépendance du moteur de reporting vis-à-vis de Grafana/Mimir.
- Traçabilité des générations.
- Validation stricte des données d'entrée.
- Reproductibilité des rapports.
- Compatibilité avec une exécution en environnement CI/CD.

## 11. Critères de réussite de la V1

La V1 sera considérée comme fonctionnelle lorsque :

1. Une pipeline GitLab permet de déclencher une génération.
2. Les configurations YAML sont correctement chargées et validées.
3. Les données JSON fictives sont analysées.
4. Les indicateurs sont calculés correctement.
5. Un PDF distinct est généré pour chaque programme demandé.
6. Le PDF contient une synthèse programme et un détail par workspace.
7. Le rendu est professionnel et lisible.
8. Les rapports sont déposés dans S3.
9. Les données manquantes sont correctement signalées.
10. L'architecture permet d'envisager une future intégration de Grafana Mimir sans réécriture du moteur de reporting.

---

**Fin du document — Product Vision**
