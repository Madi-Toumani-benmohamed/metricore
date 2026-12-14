---
title: Testing Strategy
version: 0.1
status: draft
date_created: 2026-12-14
---

# Testing Strategy

## 1. Objectif

Garantir la fiabilité des calculs, la cohérence des données et la qualité des PDF générés.

## 2. Niveaux de tests

### 2.1 Tests unitaires

Tester individuellement :
- Chargement YAML.
- Validation JSON.
- Normalisation.
- Agrégations.
- Classification.
- Calculs d'indicateurs.
- Construction des données de reporting.
- Génération des clés S3.

### 2.2 Tests d'intégration

Tester les interactions entre :
- Configuration et validation.
- JSON Provider et normalisation.
- Reporting Engine et modèle de reporting.
- Reporting Engine et PDF Renderer.
- PDF Renderer et stockage.
- Orchestrateur et pipeline complète.

### 2.3 Tests de bout en bout

Exécuter une génération complète à partir des fichiers de configuration et du jeu de données fictives.

Vérifier :
- Le code de sortie.
- Le nombre de rapports.
- La validité des PDF.
- Le contenu des rapports.
- Les artefacts produits.

## 3. Cas fonctionnels obligatoires

| Cas | Résultat attendu |
|---|---|
| Programme valide | Rapport généré |
| Programme inconnu | Erreur explicite |
| Workspace inconnu | Erreur de validation |
| Service inconnu | Erreur de validation |
| Métrique absente | Avertissement ou erreur selon le contexte |
| Valeur égale à zéro | Zéro affiché |
| Donnée manquante | Donnée indisponible |
| Métrique non applicable | Non applicable |
| Période sans observation | Couverture insuffisante |
| Plusieurs workspaces | Agrégation correcte |
| Plusieurs tenants | Agrégation correcte |
| Tous les programmes | Un PDF par programme |
| S3 indisponible | Échec de transfert signalé |

## 4. Tests de calcul

Les agrégations doivent être testées avec des jeux de valeurs connus.

Exemples :
- Somme de plusieurs compteurs.
- Moyenne pondérée.
- Maximum de plusieurs mesures.
- Dernière valeur connue.
- Valeur nulle.
- Absence d'observation.
- Fenêtres temporelles incomplètes.

Les tests doivent vérifier les résultats numériques exacts.

## 5. Tests de qualité PDF

Vérifier :
- L'existence du fichier.
- La validité du format PDF.
- Le nombre de pages.
- La présence des textes attendus.
- La présence des graphiques.
- La pagination.
- L'absence de débordements.
- La lisibilité des tableaux.

Des tests de rendu visuel doivent être réalisés sur des PDF représentatifs.

## 6. Tests de charge

Prévoir des scénarios comprenant :
- Un petit programme.
- Un programme avec plusieurs dizaines de workspaces.
- Un catalogue de plusieurs dizaines de services.
- Un volume important d'observations.

Les performances doivent rester compatibles avec une exécution GitLab CI.

## 7. Tests de sécurité

Vérifier :
- L'absence de secrets dans le dépôt.
- La validation des chemins de fichiers.
- La validation des fichiers JSON et YAML.
- L'absence d'exécution de code provenant des configurations.
- La gestion des permissions S3.
- L'absence de données sensibles dans les logs.

## 8. Qualité continue

La pipeline de validation doit exécuter :
- Ruff.
- Mypy.
- Pytest.
- Les tests d'intégration.
- Les tests de génération PDF.

Une régression sur les calculs ou le rendu PDF doit empêcher la validation du code.

---

**Fin du document — Testing Strategy**
