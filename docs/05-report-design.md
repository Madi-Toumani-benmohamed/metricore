---
title: Report Design
version: 0.1
status: draft
date_created: 2026-12-14
---

# Report Design

## 1. Objectif

Définir l'identité visuelle, la structure et les règles de présentation des rapports PDF générés par l'application.

Le rapport est destiné en priorité aux directeurs de programme.

Il doit présenter les informations de consommation des services de manière synthétique, compréhensible et exploitable.

## 2. Direction artistique

### 2.1 Identité visuelle

Style recherché :
- Moderne.
- Professionnel.
- Minimaliste.
- Orienté données.
- Inspiré des rapports exécutifs SaaS et Cloud.

Le rapport doit éviter l'apparence d'un dashboard technique imprimé.

### 2.2 Palette visuelle

Palette proposée :
- Bleu nuit : titres et éléments structurants.
- Bleu : indicateurs et données principales.
- Vert : situations favorables.
- Orange : points d'attention.
- Rouge : anomalies ou situations critiques.
- Gris clair : fonds secondaires et séparateurs.

Les couleurs ne doivent jamais être le seul moyen de communiquer un statut.

### 2.3 Typographie

Utiliser une police sans-serif lisible.

Hiérarchie recommandée :
- Titres de page : grands et affirmés.
- Sous-titres : intermédiaires.
- Corps de texte : confortable à lire.
- Données chiffrées : typographie tabulaire lorsque possible.
- Métadonnées : taille réduite mais lisible.

## 3. Format du document

- Format A4 portrait.
- Marges régulières.
- Pagination automatique.
- En-tête discret.
- Pied de page avec nom du programme et période.
- Numérotation des pages.
- Graphiques vectoriels lorsque possible.
- Tableaux adaptés à la largeur de page.

## 4. Structure du rapport

### Page 1 — Couverture

Informations :
- Nom du programme.
- Titre du rapport.
- Période analysée.
- Date de génération.
- Nombre de workspaces analysés.
- Nombre de services suivis.

La couverture doit être épurée et immédiatement identifiable.

### Page 2 — Executive Summary

Objectif : permettre de comprendre la situation globale du programme.

Indicateurs principaux :
- Nombre de workspaces.
- Nombre de services disponibles.
- Nombre de services actifs.
- Nombre de services sans activité mesurée.
- Qualité de couverture des données.

Éléments complémentaires :
- Services les plus utilisés.
- Services les moins utilisés.
- Principaux constats.
- Points d'attention.

Les observations doivent être calculées à partir des données. Aucune conclusion non justifiée ne doit être générée.

### Page 3 — Vue globale des services

Présenter :
- Comparaison de l'activité fonctionnelle.
- Répartition des niveaux d'utilisation.
- Classement des services.
- Comparaison entre workspaces.

Graphiques recommandés :
- Bar chart pour comparer les volumes d'activité.
- Bar chart horizontal pour classer les services.
- Tableau synthétique des indicateurs.

### Page 4 — Consommation technique

Présenter séparément :
- CPU.
- Mémoire.
- Stockage.
- Réseau lorsque disponible.

Graphiques :
- Bar chart pour comparer les consommations entre services.
- Évolution temporelle si les données permettent une restitution fiable.
- Tableau des valeurs moyennes et maximales selon la nature de la métrique.

Les unités doivent être explicites.

Les métriques non comparables ne doivent pas être placées sur un même axe.

### Pages suivantes — Détail des workspaces

Pour chaque workspace :

1. Nom et tenant.
2. Nombre de services disponibles.
3. Synthèse de l'activité fonctionnelle.
4. Synthèse de la consommation technique.
5. Tableau détaillé des services.
6. Indicateurs indisponibles ou non instrumentés.

Un workspace peut occuper une ou plusieurs pages selon la quantité de données.

### Dernière section — Méthodologie

Présenter :
- Période exacte.
- Sources de données.
- Définitions des indicateurs.
- Méthodes d'agrégation.
- Limites de couverture.
- Date de génération.
- Version du modèle de données.

## 5. Cartes KPI

Les indicateurs principaux peuvent être présentés sous forme de cartes.

Exemples :
- Workspaces analysés.
- Services actifs.
- Services sans activité.
- Taux de couverture des métriques.

Chaque indicateur doit comporter :
- Une valeur.
- Un libellé explicite.
- Une unité si nécessaire.
- Une explication courte lorsque son interprétation n'est pas évidente.

## 6. Règles de présentation des données

### 6.1 Valeurs manquantes

Ne jamais afficher une valeur manquante comme zéro.

Utiliser des libellés explicites :
- Donnée indisponible.
- Non instrumenté.
- Non applicable.
- Mesure égale à zéro.

### 6.2 Classement des services

Les classements doivent être basés sur une métrique clairement identifiée.

Un classement global mélangeant des métriques hétérogènes est interdit.

### 6.3 Comparaison

Les comparaisons doivent utiliser :
- La même période.
- La même unité.
- La même définition de métrique.
- Une couverture de données suffisamment comparable.

### 6.4 Graphiques

Chaque graphique doit comporter :
- Un titre explicite.
- Des axes nommés.
- Les unités.
- Une légende si nécessaire.
- Une source ou une définition de métrique lorsque cela apporte de la clarté.

Les graphiques doivent rester lisibles en impression A4.

## 7. Observations automatiques

Le système peut produire des observations simples à partir des données.

Exemples :
- Un service ne présente aucune activité mesurée sur la période.
- Un workspace concentre une part importante de l'activité.
- Un service mobilise des ressources techniques importantes.
- Certaines métriques ne disposent pas d'une couverture suffisante.

Les observations doivent être fondées sur des règles explicites et configurables.

Aucune recommandation métier ne doit être formulée sans justification.

## 8. Pagination et qualité

Le moteur doit gérer :
- Les sauts de page.
- Les tableaux longs.
- Les workspaces nombreux.
- Les graphiques volumineux.
- Les en-têtes et pieds de page.
- Les titres orphelins.
- Les débordements de contenu.

Les PDF doivent être testés automatiquement sur plusieurs tailles de programme.

## 9. Qualité attendue

Le rapport doit :
- Être lisible à l'écran.
- Être imprimable.
- Conserver une mise en page cohérente.
- Ne pas présenter de graphiques tronqués.
- Ne pas contenir de valeurs ambiguës.
- Ne pas masquer les données indisponibles.
- Être compréhensible sans connaissance des outils d'observabilité.

## 10. Évolutions possibles

Les évolutions suivantes pourront être envisagées :
- Comparaison mensuelle.
- Évolution sur plusieurs mois.
- Tendances par service.
- Analyse des écarts entre workspaces.
- Synthèse consolidée de plusieurs programmes.
- Recommandations d'optimisation.

Ces fonctionnalités ne sont pas obligatoires pour la V1.

---

**Fin du document — Report Design**
