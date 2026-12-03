# Moteur de règles déterministe

> **Statut :** implémenté et validé au Milestone 3 ; catalogue inchangé après M3. Aucune
> règle ne dépend de l'IA. Le moteur est exposé par REST, MCP, CLI et l'interface web M7.

## 1. Objectif

Le moteur évalue un `ArchitectureModel` C4 chargé par le pipeline M2 avec un catalogue de règles YAML. Il produit des résultats structurés, un statut global et une décision de quality gate.

## 2. Architecture

```text
Use case EvaluateArchitecture
  ├── ArchitectureLoader          (M2)
  ├── RuleCatalogLoader           (port)
  │     └── YamlRuleCatalogLoader (infrastructure)
  ├── RuleEngine                  (domain, pur)
  └── QualityGateEvaluator        (application)
```

- **Domain** : `RuleDefinition`, `RuleResult`, `Finding`, `RuleEngine`, évaluateurs built-in, `RelationshipOrigin`, `QualityGatePolicy`.
- **Application** : `EvaluateArchitecture`, port `RuleCatalogLoader`, `QualityGateEvaluator`.
- **Infrastructure** : PyYAML, validation Pydantic, registre `rule_type → évaluateur`.
- **Bootstrap** : `create_evaluate_architecture`.
- Le moteur est exposé depuis le M5/M6 via MCP, REST et la CLI. Ces interfaces appellent le
  use case `EvaluateArchitecture` et ne dupliquent aucune règle ; l'interface web M7
  consomme uniquement REST.

## 3. Statuts

| Statut | Signification |
|---|---|
| `PASS` | Règle évaluée et respectée |
| `FAIL` | Violation détectée |
| `INCONCLUSIVE` | Information absente, impossible de conclure |
| `NOT_APPLICABLE` | La règle ne concerne pas ce modèle |
| `ERROR` | Échec technique d'exécution de la règle |

Une erreur technique n'est jamais une conformité. Une règle `INCONCLUSIVE` n'est pas une violation.

## 4. Sévérités

`INFO`, `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`.

La sévérité est indépendante du statut : une règle `HIGH` peut être `PASS` ou `FAIL`.

## 5. Format YAML

Chaque fichier contient `version: "1"` et une liste `rules`.

```yaml
version: "1"

rules:
  - id: SEC-001
    name: Authentification déclarée
    description: Toute API exposée doit déclarer un mécanisme d'authentification accepté.
    version: "1.0.0"
    owner: architecture-governance
    created_at: "2026-11-29"
    updated_at: "2026-11-30"
    standard: "ADR-003 / Security Baseline"
    category: security
    rule_type: authentication_declared
    severity: HIGH
    enabled: true
    parameters:
      api_tags:
        - api
      authentication_property: security.authentication
      accepted_mechanisms:
        - OIDC
        - OAuth2
        - JWT
        - mTLS
        - API_KEY
    recommendation: Déclarer un mécanisme d'authentification accepté.
```

### Champs

| Champ | Rôle |
|---|---|
| `id` | Identifiant stable, format `ABC-001`, unique dans le catalogue |
| `name` | Nom lisible |
| `description` | Description fonctionnelle |
| `version` | Version sémantique de la règle |
| `owner` | Responsable |
| `created_at`, `updated_at` | Dates ISO ; `updated_at >= created_at` |
| `standard` | Référentiel ou ADR associé |
| `category` | `architecture`, `documentation`, `security`, `technology`, `communication`, `dependencies` |
| `rule_type` | Type d'évaluateur enregistré |
| `severity` | `INFO`, `LOW`, `MEDIUM`, `HIGH`, `CRITICAL` |
| `enabled` | Active ou désactive l'évaluation |
| `parameters` | Paramètres validés par le type de règle |
| `recommendation` | Action recommandée en cas de violation |

Une règle invalide, y compris désactivée, fait échouer le chargement du catalogue. Aucune règle n'est ignorée silencieusement.

### Quality gate

`rules/quality-gate.yaml` :

```yaml
version: "1"
blocking_severities:
  - CRITICAL
  - HIGH
fail_on_inconclusive: false
```

## 6. Catalogue initial

| ID | Règle | Catégorie | Sévérité | Active | `rule_type` |
|---|---|---|---|---|---|
| SEC-001 | Authentification déclarée | security | HIGH | oui | `authentication_declared` |
| DB-001 | Technologies de base autorisées | technology | HIGH | oui | `allowed_database_technology` |
| API-001 | Protocoles de communication autorisés | communication | MEDIUM | oui | `allowed_relationship_protocols` |
| ARCH-001 | Vues C4 obligatoires | documentation | MEDIUM | oui | `required_views` |
| ARCH-002 | Dépendances directes interdites | dependencies | HIGH | oui | `forbidden_dependencies` |
| ARCH-003 | Identifiants d'architecture | architecture | LOW | non | `architecture_ids_present` |
| DOC-001 | Descriptions présentes | documentation | LOW | oui | `descriptions_present` |
| TECH-001 | Technologie déclarée | technology | LOW | oui | `technologies_present` |

`ARCH-003` est désactivée par défaut car `architecture.id` reste optionnel ; elle peut être activée sans modifier le moteur.

## 7. Relations explicites et implicites

Structurizr peut générer des relations implicites. Le modèle M2 les conserve et le moteur les classe :

| Origine | Définition |
|---|---|
| `EXPLICIT` | Relation logique déclarée, sans `linked_relationship_id` |
| `IMPLIED` | Relation générée, avec `linked_relationship_id`, entre éléments logiques |
| `DEPLOYMENT` | Relation entre éléments de déploiement |
| `UNKNOWN` | Cas incohérent |

Les règles de relations acceptent `relationship_scope` :

- `EXPLICIT` — défaut ;
- `IMPLICIT` ;
- `DEPLOYMENT` ;
- `ALL`.

Les relations implicites ne sont jamais supprimées du modèle. Les règles métier les excluent par défaut pour éviter les faux positifs. Une règle qui les cible explicitement peut les évaluer.

## 8. Quality gate

- `FAIL` avec une sévérité dans `blocking_severities` → gate `FAIL`.
- `ERROR` → gate `FAIL`, toujours, indépendamment de la politique.
- `INCONCLUSIVE` → non bloquant par défaut ; `fail_on_inconclusive: true` permet de le bloquer.
- `PASS` et `NOT_APPLICABLE` → non bloquants.

Le **statut global** est distinct du gate :

- `FAIL` si au moins un `FAIL` ou `ERROR` ;
- `INCONCLUSIVE` si aucun `FAIL`/`ERROR` mais au moins un `INCONCLUSIVE` ;
- `PASS` si au moins un `PASS` et aucun `FAIL`/`ERROR`/`INCONCLUSIVE` ;
- `NOT_APPLICABLE` si aucun résultat applicable.

Ainsi, un modèle peut avoir un statut global `FAIL` avec un gate `PASS` si les seules violations sont non bloquantes.

## 9. Diagnostics M2 et résultats M3

Les diagnostics M2 (`MISSING_ARCHITECTURE_ID`, `MISSING_TECHNOLOGY`, etc.) décrivent des observations de mapping. Les règles M3 prennent des décisions de conformité avec sévérité, recommandation et impact sur le gate. Les deux sont conservés séparément dans le rapport.

## 10. Ajouter une règle

### Nouvelle instance d'un type existant

Ajouter une entrée YAML avec un `rule_type` déjà enregistré. Aucun code à modifier.

### Nouveau type de règle

1. Implémenter un évaluateur pur dans `domain/rules/builtin/`.
2. Définir ses paramètres Pydantic dans `infrastructure/rules/params.py`.
3. L'enregistrer dans `infrastructure/rules/builtin_registry.py`.
4. Ajouter des tests de comportement et de paramètres.

Le `RuleEngine` et le use case ne changent pas.

## 11. Exemples et résultats attendus

Commandes :

```powershell
uv run python scripts/evaluate_architecture.py workspace.dsl
uv run python scripts/evaluate_architecture.py examples/interventions-compliant.dsl
uv run python scripts/evaluate_architecture.py examples/interventions-incomplete.dsl
uv run python scripts/evaluate_architecture.py examples/interventions-non-compliant.dsl
uv run python scripts/evaluate_architecture.py examples/interventions-minimal.dsl
```

| Exemple | PASS | FAIL | INCONCLUSIVE | NOT_APPLICABLE | Gate | Statut global |
|---|---:|---:|---:|---:|---|---|
| `workspace.dsl` | 7 | 0 | 0 | 0 | PASS | PASS |
| `interventions-compliant.dsl` | 7 | 0 | 0 | 0 | PASS | PASS |
| `interventions-incomplete.dsl` | 1 | 2 | 1 | 3 | PASS | FAIL |
| `interventions-non-compliant.dsl` | 2 | 5 | 0 | 0 | FAIL | FAIL |
| `interventions-minimal.dsl` | 3 | 0 | 0 | 4 | PASS | PASS |

Le script retourne `0` si le gate passe et `1` s'il échoue, tout en écrivant le rapport JSON sur `stdout`.

## 12. Commandes de test

```powershell
uv run pytest -m "not integration"
uv run pytest -m integration
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
```

## 13. Limites

- Aucune analyse sémantique ni IA.
- Les règles travaillent sur le modèle C4 interne, pas sur le DSL brut.
- Les relations implicites sont exclues par défaut des règles de relations.
- Le catalogue YAML est une configuration de confiance, mais il est validé strictement avant exécution.
- Le catalogue et les résultats M3 sont inchangés depuis le M3. Ils sont désormais exposés
  par REST (`/api/v1/architectures/evaluate`), MCP (`evaluate_architecture`), la CLI
  (`evaluate`) et l'interface web M7, sans duplication de logique.
