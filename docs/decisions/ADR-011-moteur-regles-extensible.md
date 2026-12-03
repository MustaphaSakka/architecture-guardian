# ADR-011 — Moteur de règles extensible et relations Structurizr

- **Statut :** Accepté
- **Date :** 2026-11-30
- **Portée :** moteur de conformité M3
- **Décideurs :** équipe Architecture Guardian

---

## Contexte

Le moteur de conformité doit :

- charger des règles externalisées en YAML ;
- valider strictement leur configuration ;
- exécuter des contrôles déterministes sans IA ;
- produire des résultats traçables ;
- calculer un quality gate configurable ;
- rester extensible sans modifier son orchestration ;
- distinguer les relations Structurizr explicites et implicites.

Le modèle C4 interne M2 conserve `linked_relationship_id`, les tags et les identifiants, mais ne contient pas de champ `origin` explicite.

## Décision

### Séparation des responsabilités

- **Domain** : `RuleDefinition`, `RuleResult`, `Finding`, `RuleEngine`, évaluateurs built-in, `RelationshipOrigin`, `RelationshipScope`, `QualityGatePolicy`.
- **Application** : port `RuleCatalogLoader`, use case `EvaluateArchitecture`, service `QualityGateEvaluator`.
- **Infrastructure** : chargement PyYAML, validation Pydantic, registre `rule_type → évaluateur`.
- **Bootstrap** : `create_evaluate_architecture`.
- Aucune interface REST/MCP/CLI métier en M3. État au M3 uniquement : les interfaces
  livrées depuis M5/M6 réutilisent ce moteur, sans logique métier dupliquée.

### Catalogue et extensibilité

- Une règle est un objet YAML validé strictement.
- Un `rule_type` est associé à un évaluateur pur et à un modèle Pydantic de paramètres.
- Ajouter une instance d'un type existant ne nécessite que du YAML.
- Ajouter un type nécessite un évaluateur, un modèle de paramètres et un enregistrement ; le moteur d'orchestration ne change pas.
- Une règle invalide, même désactivée, fait échouer le chargement.

### Relations explicites et implicites

`RelationshipOrigin` distingue :

- `EXPLICIT` : relation logique sans `linked_relationship_id` ;
- `IMPLIED` : relation Structurizr générée, avec `linked_relationship_id`, entre éléments logiques ;
- `DEPLOYMENT` : relation entre éléments de déploiement ;
- `UNKNOWN` : cas incohérent.

Les règles de relations utilisent `relationship_scope` :

- `EXPLICIT` par défaut ;
- `IMPLICIT` ;
- `DEPLOYMENT` ;
- `ALL`.

Les relations implicites restent dans le modèle ; elles sont simplement exclues par défaut des règles métier pour éviter les faux positifs.

### Quality gate

- Les résultats `FAIL` dont la sévérité est dans `blocking_severities` bloquent.
- Les résultats `ERROR` bloquent toujours.
- `INCONCLUSIVE` est non bloquant par défaut, configurable.
- Le statut global est distinct du gate : un `FAIL` non bloquant produit un statut global `FAIL` mais un gate `PASS`.
- La politique projet est dans `rules/quality-gate.yaml`.

## Alternatives étudiées

| Alternative | Raison du rejet |
|---|---|
| Switch géant dans le use case | Ajout de règle modifiant l'orchestration |
| Règles codées en dur | Catalogue non externalisé, moins traçable |
| Moteur de politiques externe (OPA/Rego) | Sur-dimensionné pour le MVP |
| Évaluation IA des règles | Non déterministe, interdite pour la conformité |
| Suppression des relations implicites au mapping | Perte d'information et non-respect du modèle M2 |
| Application des règles à toutes les relations | Faux positifs sur les relations générées |

## Conséquences positives

- Ajout de règles sans modification du moteur.
- Validation stricte et erreurs explicites.
- Résultats traçables par élément et relation.
- Distinction explicite des relations Structurizr.
- Quality gate configurable et séparé du statut global.
- Aucune dépendance IA.

## Conséquences négatives

- Un nouveau type de règle nécessite du code et un enregistrement.
- Le catalogue YAML doit être maintenu.
- Les paramètres spécifiques doivent être documentés et testés.
- Les relations implicites peuvent nécessiter une règle dédiée si un contrôle les concerne.

## Points de vigilance

- Ne jamais ignorer une règle invalide.
- Ne jamais considérer un `ERROR` comme un `PASS`.
- Ne jamais fusionner statut global et quality gate.
- Ne jamais supprimer les relations implicites du modèle.
- Documenter chaque nouveau `rule_type` et ses paramètres.

## Références

- [ADR-003](ADR-003-regles-deterministes-ia-consultative.md)
- [Documentation du moteur](../rules.md)
- [Architecture cible](../architecture/architecture.md)
