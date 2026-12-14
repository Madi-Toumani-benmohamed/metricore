---
title: Development Roadmap
version: 0.1
status: draft
date_created: 2026-12-14
---

# Development Roadmap & Backlog

## 1. Objectif

Définir les phases de développement de la V1 et les tâches attendues de l'agent IA.

Le développement doit être progressif, testable et modulaire.

Chaque phase doit produire un résultat fonctionnel et vérifiable.

## 2. Vue globale

| Phase | Objectif | Priorité |
|---|---|---|
| 0 | Initialisation du projet | P0 |
| 1 | Configuration et référentiels | P0 |
| 2 | Modèle de données JSON | P0 |
| 3 | Moteur de calcul | P0 |
| 4 | Génération PDF | P0 |
| 5 | Stockage S3 | P1 |
| 6 | GitLab CI | P0 |
| 7 | Validation et finalisation | P0 |

## 3. Phase 0 — Initialisation

### Tâches

- [ ] Créer l'arborescence du projet.
- [ ] Initialiser le projet Python.
- [ ] Configurer uv.
- [ ] Ajouter Pydantic.
- [ ] Ajouter pytest.
- [ ] Ajouter Ruff.
- [ ] Configurer mypy.
- [ ] Créer le Dockerfile.
- [ ] Créer le README.
- [ ] Configurer les conventions de développement.
- [ ] Ajouter les instructions AGENTS.md.

### Critères d'acceptation

- Le projet s'installe correctement.
- Les dépendances sont verrouillées.
- Les outils de qualité fonctionnent.
- Un premier test automatisé passe.
- Le conteneur peut être construit.

## 4. Phase 1 — Configuration

### Tâches

- [ ] Implémenter le chargement YAML.
- [ ] Définir les modèles Pydantic.
- [ ] Implémenter programs.yaml.
- [ ] Implémenter services.yaml.
- [ ] Implémenter report.yaml.
- [ ] Vérifier les identifiants uniques.
- [ ] Vérifier les relations programme/tenant/workspace.
- [ ] Vérifier les références aux services.
- [ ] Ajouter des messages d'erreur explicites.

### Critères d'acceptation

- Les trois fichiers YAML sont chargés.
- Les configurations invalides sont rejetées.
- Les références incohérentes sont détectées.
- Les tests unitaires passent.

## 5. Phase 2 — Modèle de données

### Tâches

- [ ] Définir le schéma JSON.
- [ ] Définir les modèles d'observations.
- [ ] Implémenter le JSON Provider.
- [ ] Implémenter la validation des observations.
- [ ] Gérer les unités.
- [ ] Gérer les fenêtres temporelles.
- [ ] Gérer les statuts de disponibilité.
- [ ] Détecter les observations dupliquées.
- [ ] Générer un jeu de données fictives représentatif.

### Critères d'acceptation

- Le JSON Provider retourne des objets normalisés.
- Les données invalides sont détectées.
- Les données manquantes restent distinctes des zéros.
- Le jeu de données couvre plusieurs programmes, tenants, workspaces et services.

## 6. Phase 3 — Reporting Engine

### Tâches

- [ ] Implémenter les agrégations génériques.
- [ ] Implémenter les sommes.
- [ ] Implémenter les moyennes pondérées.
- [ ] Implémenter les minimums et maximums.
- [ ] Implémenter les dernières valeurs.
- [ ] Implémenter les comptages.
- [ ] Implémenter les regroupements par programme.
- [ ] Implémenter les regroupements par workspace.
- [ ] Implémenter les regroupements par service.
- [ ] Implémenter la classification de l'utilisation.
- [ ] Implémenter les contrôles de qualité des données.
- [ ] Construire le modèle de reporting final.

### Critères d'acceptation

- Les calculs sont déterministes.
- Les résultats sont indépendants de la source.
- Les unités sont respectées.
- Les données absentes ne sont pas assimilées à zéro.
- Les résultats sont couverts par des tests unitaires.

## 7. Phase 4 — Génération PDF

### Tâches

- [ ] Créer l'identité visuelle.
- [ ] Développer le template de couverture.
- [ ] Développer la synthèse exécutive.
- [ ] Développer la vue globale des services.
- [ ] Développer la consommation technique.
- [ ] Développer les détails par workspace.
- [ ] Développer la méthodologie.
- [ ] Générer les graphiques.
- [ ] Implémenter la pagination dynamique.
- [ ] Gérer les tableaux longs.
- [ ] Ajouter les métadonnées PDF.
- [ ] Tester le rendu sur plusieurs volumes de données.

### Critères d'acceptation

- Le PDF est valide.
- Le rendu respecte le format A4.
- Les graphiques sont lisibles.
- Aucun tableau n'est tronqué.
- Les rapports sont cohérents pour les petits et grands programmes.
- Les données affichées correspondent aux résultats du moteur de calcul.

## 8. Phase 5 — Stockage S3

### Tâches

- [ ] Définir le contrat Storage Provider.
- [ ] Implémenter le S3 Provider.
- [ ] Configurer le bucket.
- [ ] Configurer les identifiants via variables d'environnement.
- [ ] Définir les clés d'objets.
- [ ] Implémenter l'upload.
- [ ] Vérifier les transferts.
- [ ] Gérer les erreurs.
- [ ] Prévoir une politique de conservation de six mois minimum.

### Critères d'acceptation

- Les PDF sont correctement déposés.
- Les chemins sont déterministes.
- Les erreurs S3 sont correctement remontées.
- Aucun secret n'est présent dans Git.

## 9. Phase 6 — GitLab CI

### Tâches

- [ ] Créer le fichier .gitlab-ci.yml.
- [ ] Définir les étapes de validation.
- [ ] Définir les variables de pipeline.
- [ ] Ajouter le choix du programme.
- [ ] Ajouter les paramètres de période.
- [ ] Ajouter la sélection de source JSON.
- [ ] Intégrer le moteur de reporting.
- [ ] Publier les PDF comme artefacts.
- [ ] Intégrer le stockage S3.
- [ ] Configurer les règles de déclenchement manuel.

### Critères d'acceptation

- La pipeline est exécutable depuis GitLab.
- Les paramètres sont correctement transmis.
- Un programme spécifique peut être généré.
- Tous les programmes peuvent être générés.
- Les rapports sont disponibles dans S3.
- Les échecs provoquent un statut de pipeline approprié.

## 10. Phase 7 — Validation finale

### Tâches

- [ ] Exécuter tous les tests unitaires.
- [ ] Exécuter les tests d'intégration.
- [ ] Tester plusieurs programmes.
- [ ] Tester un programme sans activité.
- [ ] Tester des données manquantes.
- [ ] Tester des métriques non instrumentées.
- [ ] Tester des périodes personnalisées.
- [ ] Tester un échec S3.
- [ ] Tester les PDF générés.
- [ ] Vérifier les logs.
- [ ] Vérifier la documentation.
- [ ] Vérifier la construction Docker.
- [ ] Effectuer une génération complète depuis GitLab CI.

### Critères d'acceptation

La V1 est considérée comme terminée lorsque toutes les fonctionnalités P0 sont opérationnelles et que les tests critiques passent.

## 11. Priorisation

P0 : indispensable pour livrer la V1.

P1 : nécessaire pour une exploitation complète.

P2 : amélioration ultérieure.

Les fonctionnalités suivantes sont hors périmètre initial :
- Intégration Mimir.
- Interface web.
- Envoi automatique d'emails.
- Analyse prédictive.
- Recommandations générées par IA.
- Comparaisons historiques avancées.

## 12. Règle de développement pour l'agent IA

L'agent doit respecter l'ordre des phases.

Il ne doit pas commencer une phase tant que les critères d'acceptation de la précédente ne sont pas satisfaits.

Chaque phase doit inclure :
- L'implémentation.
- Les tests.
- La documentation nécessaire.
- Un résumé des changements.
- Les éventuels points bloquants.

L'agent ne doit pas considérer une fonctionnalité comme terminée simplement parce que son code a été écrit. Elle doit être testée et vérifiée.

---

**Fin du document — Development Roadmap**
