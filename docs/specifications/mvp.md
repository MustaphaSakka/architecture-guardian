# Spécification du MVP — Architecture Guardian

> **Statut :** spécification de cadrage du Milestone 0, mise à jour après le M5. Les Milestones 1, 2, 3 et 4 sont validés. Le Milestone 5 implémente le serveur MCP stdio ; il est en attente de validation. Le test live OpenCode Go n'a pas été exécuté faute de clé. Le Milestone 6 n'est pas démarré.
> Les choix techniques sont marqués selon leur statut : **Validé**, **Validé sous réserve**, **À vérifier**, **En attente de décision**.

---

## 1. Objectif et périmètre

Le MVP doit permettre à un architecte de :

1. charger un workspace Structurizr DSL ;
2. valider sa structure ;
3. convertir le modèle en représentation C4 interne ;
4. exécuter des règles de conformité déterministes ;
5. produire un rapport JSON et HTML ;
6. obtenir une analyse qualitative optionnelle via OpenCode Go et DeepSeek V4.1 Flash ;
7. comparer deux modèles de manière déterministe ;
8. utiliser les mêmes fonctionnalités via REST, MCP et CLI ;
9. exécuter les contrôles dans GitLab CI/CD.

### Hors périmètre

- Architecture Drift.
- Agent IA autonome utilisant des outils MCP.
- Persistance en base de données.
- Détection sémantique complexe des changements.
- Authentification des utilisateurs de l'API.

---

## 2. Acteurs et cas d'utilisation

| Acteur | Cas d'utilisation |
|---|---|
| Architecte | Valider un modèle, consulter les violations, lire les recommandations |
| Architecte | Comparer deux versions d'un modèle |
| Développeur / CI | Exécuter les contrôles dans une pipeline |
| Client MCP (Claude Code, IDE) | Charger, valider et analyser un modèle via des outils |
| Administrateur | Configurer les règles, les racines autorisées et l'activation IA |

---

## 3. Exigences fonctionnelles

### F1 — Chargement et validation Structurizr

- Accepter un DSL inline ou une référence logique à un fichier `.dsl`.
- Résoudre les références uniquement dans les racines allowlistées (`architecture/` par défaut).
- Refuser les chemins absolus, la traversée `..`, les symlinks hors racine et les extensions non autorisées.
- Exécuter l'outil officiel Structurizr :
  - `validate -workspace <fichier>` ;
  - `export -workspace <fichier> -format json -output <répertoire>`.
- Exécuter sans shell, avec timeout et environnement minimal.
- Nettoyer les fichiers temporaires.
- Retourner une erreur structurée si le DSL est invalide.

**Statut :** implémenté et validé au M2 avec le WAR réel et Java 27 local / Java 21 Docker.

### F2 — Modèle C4 interne

- Convertir le JSON Structurizr en `ArchitectureModel`.
- Conserver : personnes, systèmes, containers, composants, relations, technologies, tags, propriétés, vues.
- Conserver la provenance : workspace logique, hash, version d'outil.
- Ne pas exposer les types Structurizr au domaine.
- Ne pas inventer de propriété absente.
- Signaler les constructions non mappées sans les interpréter.

**Statut :** implémenté au M2 (`ArchitectureModel`, `Element`, `Relationship`, `View`, diagnostics).

### F3 — Moteur de règles déterministe

- Charger les règles YAML.
- Valider leur schéma avec Pydantic à la frontière.
- Exécuter chaque règle sur le modèle interne.
- Produire des résultats structurés.
- Ne jamais appeler l'IA depuis le moteur.
- Permettre l'ajout d'une instance de règle par YAML seul.
- Permettre l'ajout d'un nouveau type via un évaluateur et un enregistrement, sans modifier l'orchestration.

**Statut :** implémenté au M3 (`EvaluateArchitecture`, catalogue YAML, moteur, quality gate). Voir [docs/rules.md](../rules.md).

### F4 — Analyse IA optionnelle

- Désactivée par défaut.
- Activée par configuration explicite et, en mode OpenCode Go, par `OPENCODE_API_KEY`.
- Fournisseur initial : OpenCode Go Chat Completions, modèle `deepseek-v4.1-flash`.
- URL de base, modèle, timeout, tokens et format de réponse configurables.
- Un seul appel HTTP sans état par analyse, sans outils, sans historique et sans retry.
- Aucun SDK Anthropic, aucun SDK OpenAI, aucune API officielle DeepSeek.
- JSON simple validé par Pydantic strict ; `response_format=json_object` optionnel.
- Mode mock déterministe et mode désactivé.
- Aucun appel IA réel nécessaire pour développer ou tester les milestones M1 à M4.
- Aucun framework d'agents dans le MVP.
- Résultats séparés des contrôles déterministes ; M3 reste autoritaire.
- Traçabilité des risques, preuves et grounding.

**Statut :** implémenté au M4. Test live non exécuté faute de clé. Voir [docs/ai-analysis.md](../ai-analysis.md).

### F5 — Serveur MCP

- Serveur autonome, indépendant de l'API REST.
- SDK officiel `mcp` 2.3.0, `MCPServer`.
- Outils en lecture/analyse : `load_architecture`, `evaluate_architecture`, `analyze_architecture`.
- Handlers fins appelant les cas d'utilisation.
- Schémas d'entrée/sortie Pydantic et sorties structurées.
- Annotations read-only.
- Transport `stdio` uniquement.
- `get_analysis_report` non exposé faute de persistance.
- `compare_architectures` différé.

**Statut :** implémenté au M5, en attente de validation. Voir [docs/mcp.md](../mcp.md).

### F6 — API REST

- Endpoints Pydantic, OpenAPI, erreurs centralisées.
- Validation stricte des entrées.
- Aucune logique métier dans les routers.
- Refus des chemins non autorisés.
- Réponses cohérentes et traçables.

### F7 — CLI et reporting

- Commandes : `validate`, `analyze`, `report`, `compare`, `rules`.
- Rapport JSON canonique.
- Rapport HTML dérivé, auto-échappé, sans ressource externe.
- Codes de sortie adaptés à la CI.

### F8 — Comparaison déterministe

- Comparer deux modèles C4 chargés.
- Privilégier les identifiants stables (`architecture.id`, puis identifiant Structurizr).
- Utiliser une clé naturelle en repli.
- Détecter les renommages comme des modifications lorsqu'un identifiant stable existe.
- Exposer les paires ambiguës dans `possible_renames` plutôt que de les classer automatiquement.
- Identifier éléments ajoutés, supprimés, modifiés.
- Identifier relations ajoutées, supprimées, modifiées.
- Aucune IA, aucune analyse sémantique.
- Cas d'utilisation unique réutilisé par REST, MCP et CLI.

### F9 — GitLab CI/CD

- Lint, tests, validation, rapport.
- Analyse IA optionnelle.
- Artifacts JSON/HTML.
- Quality gate.
- Aucun secret dans les logs ou artifacts.
- Validation locale possible avant l'intégration distante.

---

## 4. Conventions de modélisation pour les règles

Les règles s'appuient sur des tags et propriétés explicites. Ces conventions sont volontairement simples et documentées ; une information absente produit `INCONCLUSIVE` lorsque la règle ne peut pas conclure.

| Convention | Valeur | Usage |
|---|---|---|
| Tag `api` | Élément exposant une API | SEC-001 |
| Tag `database` | Élément de stockage | DB-001, ARCH-002 |
| Tag `frontend` | Interface utilisateur | ARCH-002 |
| Tag `external-system` | Système externe | Documentation / règles futures |
| Propriété `security.authentication` | `OIDC`, `OAuth2`, `JWT`, `mTLS`, `API_KEY`, etc. | SEC-001 |
| Propriété de relation `protocol` | `HTTPS`, `GRPC`, `AMQP`, `JDBC`, etc. | API-001 |
| Technologie Structurizr | Technologie déclarée de l'élément | DB-001 |

Pour API-001, le protocole est lu en priorité dans la propriété `protocol` de la relation, puis dans le champ `technology`. Une valeur absente produit `INCONCLUSIVE`.

---

## 5. Catalogue de règles initial

| ID | Nom | Catégorie | Sévérité | Comportement |
|---|---|---|---|---|
| **SEC-001** | Authentification déclarée | Sécurité | `HIGH` | Tout élément `api` doit déclarer `security.authentication`. Aucun élément `api` → `NOT_APPLICABLE`. Élément `api` sans déclaration → `FAIL`. |
| **DB-001** | Technologies de base autorisées | Technologie | `HIGH` | Tout élément `database` doit utiliser PostgreSQL ou MariaDB. Technologie absente → `INCONCLUSIVE`. Technologie non autorisée → `FAIL`. Aucun élément `database` → `NOT_APPLICABLE`. |
| **API-001** | Protocoles de communication autorisés | Communication | `MEDIUM` | Les relations container → container doivent utiliser un protocole autorisé (`HTTPS`, `GRPC`, `AMQP`, `JDBC`). Protocole absent → `INCONCLUSIVE`. Protocole non autorisé → `FAIL`. |
| **ARCH-001** | Vues C4 obligatoires | Documentation | `MEDIUM` | Les vues `systemContext` et `container` doivent être présentes. Vue absente → `FAIL`. |
| **ARCH-002** | Dépendances directes interdites | Dépendances | `HIGH` | Les relations directes correspondant à une paire source/destination interdite produisent `FAIL`. Sélecteurs absents du modèle → `NOT_APPLICABLE`. |
| **ARCH-003** | Identifiants d'architecture | Architecture | `LOW` | `architecture.id` attendu sur les éléments et relations explicites. Désactivée par défaut. |
| **DOC-001** | Descriptions présentes | Documentation | `LOW` | Les éléments et relations explicites doivent être décrits. |
| **TECH-001** | Technologie déclarée | Technologie | `LOW` | Les containers et composants doivent déclarer leur technologie. |

### Statuts

- `PASS` : règle évaluée et satisfaite.
- `FAIL` : règle évaluée et violée.
- `INCONCLUSIVE` : information nécessaire absente.
- `NOT_APPLICABLE` : règle non applicable au modèle.
- `ERROR` : erreur d'exécution ou de configuration.

### Quality gate

- Défaut du domaine : seules les violations `CRITICAL` bloquent.
- Politique du projet : `rules/quality-gate.yaml` bloque `CRITICAL` et `HIGH`.
- `INCONCLUSIVE` est non bloquant par défaut, configurable via `fail_on_inconclusive`.
- Les autres niveaux sont signalés.
- Les erreurs `ERROR` bloquent toujours, indépendamment de la politique.
- Le statut global est distinct du quality gate.

---

## 6. Format YAML des règles

Chaque règle contient les métadonnées suivantes :

```yaml
version: "1"

rules:
  - id: DB-001
    name: Technologies de base de données autorisées
    description: Seules PostgreSQL et MariaDB sont autorisées pour les bases du système.
    version: "1.0.0"
    owner: architecture-governance
    created_at: "2026-11-29"
    updated_at: "2026-11-29"
    standard: "ADR-003 / Standard Data"
    category: technology
    rule_type: allowed_database_technology
    severity: HIGH
    enabled: true
    recommendation: "Remplacer la technologie par PostgreSQL ou MariaDB, ou documenter une dérogation."
    parameters:
      database_tags:
        - database
      allowed_technologies:
        - PostgreSQL
        - MariaDB
```

### Règles de validation

- `id` unique et immuable.
- `version` sémantique.
- `severity` dans l'énumération autorisée.
- `type` connu du registre.
- `params` validés par le schéma de l'évaluateur.
- `enabled=false` : règle chargée mais non exécutée ; elle apparaît dans le catalogue.
- Un type inconnu ou des paramètres invalides font échouer le chargement.

---

## 7. Contrat de l'analyse IA

### 7.1 Entrée

L'analyse reçoit un `ArchitectureAnalysisRequest` construit par l'application :

- l'identité du workspace ;
- les éléments C4 réduits à un contexte sûr ;
- les relations C4 avec leur origine (`EXPLICIT`, `IMPLIED`, `DEPLOYMENT`, `UNKNOWN`) et l'indicateur `evaluated_by_default_rules` ;
- les résultats M3 réduits (règle, statut, sévérité, message, recommandation, références, findings) ;
- les statistiques de contexte, avertissements, troncatures et omissions.

Les descriptions, noms, tags et propriétés sont des **données non fiables**. Les propriétés et textes sensibles sont expurgés. Le contexte est borné et délimité par un nonce aléatoire.

### 7.2 Sortie structurée

```json
{
  "summary": "Synthèse qualitative",
  "overall_assessment": "SOUND | CONCERNS | SIGNIFICANT_RISKS | CRITICAL_RISKS | INSUFFICIENT_EVIDENCE",
  "risks": [
    {
      "id": "RISK-001",
      "title": "Couplage direct entre le frontend et la base",
      "description": "Description du risque",
      "severity": "LOW | MEDIUM | HIGH | CRITICAL",
      "confidence": 0.85,
      "recommendation": "Recommandation justifiée",
      "affected_element_ids": ["container:frontend"],
      "affected_relationship_ids": ["rel-001"],
      "related_rule_ids": ["ARCH-002"],
      "evidence": [
        {
          "source": "MODEL_OBSERVATION | M3_RULE_RESULT | AI_INFERENCE",
          "description": "Preuve",
          "element_id": null,
          "relationship_id": null,
          "rule_id": "ARCH-002"
        }
      ]
    }
  ],
  "recommendations": [
    {
      "id": "REC-001",
      "title": "Titre",
      "description": "Description",
      "priority": "LOW | MEDIUM | HIGH | CRITICAL",
      "related_risk_ids": ["RISK-001"],
      "related_rule_ids": ["ARCH-002"],
      "affected_element_ids": ["container:frontend"],
      "affected_relationship_ids": [],
      "evidence": []
    }
  ],
  "observations": [
    {
      "id": "OBS-001",
      "text": "Constat",
      "source": "MODEL_OBSERVATION | M3_RULE_RESULT | AI_INFERENCE",
      "element_ids": ["container:frontend"],
      "relationship_ids": [],
      "rule_ids": []
    }
  ],
  "hypotheses": [
    {
      "id": "HYP-001",
      "text": "Hypothèse",
      "rationale": "Justification",
      "element_ids": [],
      "relationship_ids": [],
      "rule_ids": []
    }
  ],
  "missing_information": [
    {
      "id": "MISS-001",
      "description": "Information absente",
      "impact": "Impact",
      "element_ids": [],
      "relationship_ids": [],
      "rule_ids": []
    }
  ]
}
```

Le champ `grounded` n'est jamais produit par le modèle. `status`, `metadata`, `grounding_warnings` et `context_warnings` sont également ajoutés par l'application.

### 7.3 Validation et grounding

- La réponse est validée par un modèle Pydantic strict, `extra="forbid"`.
- `confidence` est borné à `[0, 1]`.
- `severity`, `priority`, `overall_assessment` et `source` utilisent des énumérations.
- Toute référence à un élément, une relation ou une règle est vérifiée contre le modèle et le rapport M3.
- Une référence inconnue est retirée des champs concernés, consignée dans `grounding_warnings`, et l'élément est marqué `grounded=false` si aucune référence valide ne subsiste.
- Un risque non ancré reste consultatif et ne doit jamais être présenté comme un fait.
- Les risques et recommandations IA ne sont jamais fusionnés avec les résultats déterministes.
- L'IA ne peut pas modifier un statut de règle, le statut global ou le quality gate.
- Un avertissement est ajouté si l'évaluation globale de l'IA est plus favorable que le gate M3.

### 7.4 Gestion des erreurs

- IA désactivée → `SKIPPED` avec `AI_DISABLED`.
- Clé absente → `FAILED` avec `AI_NOT_CONFIGURED`.
- Workspace sans élément analysable → `SKIPPED` avec `AI_INSUFFICIENT_CONTEXT`.
- Contexte minimal trop grand → `FAILED` avec `AI_CONTEXT_TOO_LARGE`.
- Erreur d'authentification, rate limit, timeout, erreur serveur → `FAILED`, rapport déterministe conservé.
- Refus du modèle → `REFUSED` avec `AI_REFUSED`.
- `max_tokens` atteint ou JSON/schéma invalide → `FAILED` avec `AI_INVALID_RESPONSE`.
- Aucun retry automatique. Aucune clé, aucun en-tête, aucun prompt complet, aucune réponse complète dans les logs par défaut.

---

## 8. Contrat de comparaison

### Principes

- Comparaison structurelle et déterministe, sans IA et sans analyse sémantique.
- Le même cas d'utilisation `CompareArchitectures` est utilisé par REST (`POST /compare`), MCP (`compare_architectures`) et la CLI (`compare`).
- Les identifiants stables sont privilégiés pour éviter de transformer un renommage en suppression + création.
- Aucune paire ambiguë n'est fusionnée silencieusement.

### Identité des éléments

Ordre de résolution :

1. **Identifiant explicite** : propriété `architecture.id` sur l'élément. C'est la convention recommandée et la plus fiable.
2. **Identifiant Structurizr** : identifiant présent dans le JSON exporté, utilisé seulement s'il existe dans les deux modèles et si le type d'élément correspond. Il est considéré comme un indice de stabilité, pas comme une garantie absolue entre deux exports.
3. **Clé naturelle** : `(type, nom normalisé)`.
4. **Renommage possible** : après appariement, si un élément supprimé et un élément ajouté ont le même type et le même parent, et qu'ils sont les seuls candidats de ce groupe, ils sont exposés dans `possible_renames` avec une confiance `LOW`. Ils ne sont pas comptés comme ajout/suppression certains.

Normalisation des noms : Unicode NFC, trim, espaces multiples réduits, comparaison sensible à la casse par défaut.

Champs comparés pour une modification : `name`, `description`, `technology`, `tags`, `properties`, `parent`. Les tags sont normalisés en minuscules et triés ; les propriétés sont triées par clé.

### Identité des relations

Ordre de résolution :

1. **Identifiant explicite** : propriété `architecture.id` sur la relation.
2. **Identifiant Structurizr** : identifiant présent dans les deux modèles.
3. **Clé naturelle** : `(clé source, clé destination, description normalisée)`.
4. **Renommage possible** : si une relation supprimée et une relation ajoutée ont la même source et la même destination, et qu'elles sont les seules candidates de ce groupe, elles sont exposées dans `possible_renames` avec une confiance `LOW`.

Les descriptions de relations utilisent la même normalisation que les noms. Les tags et propriétés suivent les mêmes règles de normalisation que pour les éléments.

Champs comparés pour une modification : `description`, `technology`, `tags`, `properties`, `source`, `destination`.

Un renommage avec identifiant stable est donc une **modification**, pas une suppression + création.

### Résultat

```json
{
  "base": {"workspace": "v1.dsl", "hash": "..."},
  "target": {"workspace": "v2.dsl", "hash": "..."},
  "elements": {
    "added": [],
    "removed": [],
    "modified": [
      {
        "key": "container:api",
        "match_basis": "EXPLICIT_ID | STRUCTURIZR_ID | NATURAL_KEY",
        "changes": [
          {"field": "name", "before": "API", "after": "API Interventions"},
          {"field": "technology", "before": "Flask", "after": "FastAPI"}
        ]
      }
    ],
    "possible_renames": [
      {
        "from": {"key": "container:old-name", "name": "Ancien nom"},
        "to": {"key": "container:new-name", "name": "Nouveau nom"},
        "confidence": "LOW",
        "reason": "same_type_same_parent_unique_candidate"
      }
    ]
  },
  "relationships": {
    "added": [],
    "removed": [],
    "modified": [],
    "possible_renames": []
  },
  "summary": {
    "elements_added": 0,
    "elements_removed": 0,
    "elements_modified": 0,
    "elements_possible_renames": 0,
    "relationships_added": 0,
    "relationships_removed": 0,
    "relationships_modified": 0,
    "relationships_possible_renames": 0
  }
}
```

### Limites

- Les vues ne sont pas comparées dans le MVP.
- Sans identifiant stable, un renommage peut rester ambigu ; il est alors signalé comme `possible_renames` plutôt que classé automatiquement.
- Aucune similarité sémantique, aucun embeddings, aucune IA.
- Les identifiants Structurizr internes peuvent être régénérés ; la convention `architecture.id` est recommandée pour les modèles comparés de manière récurrente.

**Statut :** stratégie de correspondance **conçue** ; implémentation et tests **différés** après le M5.

---

## 9. Contrat API REST

### Endpoints

| Méthode | Chemin | Rôle |
|---|---|---|
| POST | `/api/v1/architectures/validate` | Validation Structurizr + règles |
| POST | `/api/v1/architectures/analyze` | Validation + analyse IA optionnelle |
| POST | `/api/v1/architectures/compare` | Comparaison déterministe, même cas d'utilisation que MCP et CLI |
| GET | `/api/v1/architectures/rules` | Catalogue des règles |
| GET | `/health` | Santé applicative — endpoint canonique M1 |
| GET | `/api/v1/health` | Alias du contrat M0, même handler |

### Entrée de validation / analyse

```json
{
  "workspace": {
    "type": "reference",
    "path": "examples/interventions-compliant.dsl"
  },
  "ruleset": "default",
  "include_ai": false
}
```

Ou :

```json
{
  "workspace": {
    "type": "inline",
    "content": "workspace { ... }"
  }
}
```

- `path` est relatif à une racine allowlistée.
- `include_ai` est ignoré pour `/validate`.
- `/analyze` retourne aussi le rapport déterministe si l'IA échoue.

### Entrée de comparaison

```json
{
  "base": {
    "type": "reference",
    "path": "examples/interventions-v1.dsl"
  },
  "target": {
    "type": "reference",
    "path": "examples/interventions-v2.dsl"
  }
}
```

`/compare`, `compare_architectures` et `guardian compare` utilisent le même cas d'utilisation et la même stratégie d'identité décrite en section 8.

### Erreurs

Format `application/problem+json` :

```json
{
  "type": "https://architecture-guardian/errors/PATH_NOT_ALLOWED",
  "title": "Chemin non autorisé",
  "status": 403,
  "detail": "Le chemin demandé n'est pas dans une racine autorisée.",
  "instance": "/api/v1/architectures/validate",
  "analysis_id": "..."
}
```

Codes stables : `INVALID_WORKSPACE`, `WORKSPACE_NOT_FOUND`, `PATH_NOT_ALLOWED`, `STRUCTURIZR_ERROR`, `RULE_CONFIGURATION_ERROR`, `AI_UNAVAILABLE`, `AI_FAILED`.

---

## 10. Contrat MCP

| Outil | Entrée | Sortie |
|---|---|---|
| `load_architecture` | `workspace_path` | Identité, compteurs C4, vues, diagnostics |
| `evaluate_architecture` | `workspace_path` | Statut global, quality gate, résultats M3, findings, recommandations |
| `analyze_architecture` | `workspace_path`, `enable_ai` optionnel | Résumé M3 + rapport M4 complet |

- Les outils sont read-only (`read_only_hint=True`, `destructive_hint=False`, `open_world_hint=False`).
- Les erreurs sont retournées de manière structurée via `ToolError`.
- Les handlers ne contiennent aucune logique métier.
- Les mêmes cas d'utilisation sont utilisés par REST et MCP.
- Le serveur MCP fonctionne sans l'API REST.
- `get_analysis_report` n'est pas exposé sans persistance.
- `compare_architectures` reste différé.

---

## 11. Contrat du rapport

### JSON

Sections obligatoires :

1. `schema_version`
2. `report_id`
3. `generated_at`
4. `application`
5. `architecture` : nom, description, hash, éléments, relations, vues
6. `structurizr_validation` : statut, version, erreurs éventuelles
7. `deterministic_validation` : résultats, synthèse, quality policy
8. `ai_analysis` : statut, modèle, analyse, grounding warnings
9. `comparison` : optionnel
10. `recommendations`
11. `synthesis`
12. `metadata` : versions, durée, analyse_id

### Règles de contenu

- Séparation explicite entre `deterministic_validation` et `ai_analysis`.
- Aucun secret.
- Aucun chemin absolu.
- Aucune clé API.
- Les références non ancrées de l'IA sont signalées.
- Le HTML est dérivé du JSON et auto-échappé.

---

## 12. Statut des décisions

| Sujet | Décision | Statut | Preuve / action |
|---|---|---|---|
| Langage | Python 3.13 | **Validé** | Version disponible ; installation M1 |
| Gestion dépendances | `uv` + `uv.lock` | **Validé** | `uv` 0.13.10 disponible |
| Structurizr | Outil officiel 2026.09.19, validate + export JSON | **Validé** | WAR réel, validate/export/mapping testés au M2 |
| WAR Structurizr | SHA-256 `AC1A2806…90F1` | **Validé** | Vérifié au téléchargement et au chargement |
| Java | Java 27 local, Java 21 Docker | **Validé** | Exécution réelle M2 |
| FastAPI | 0.165.0 | **Validé** | Installé et testé au M1 |
| Pydantic | 2.14.4 | **Validé** | Installé et testé au M1 |
| pydantic-settings | 2.16.3 | **Validé** | Installé et testé au M1 |
| Uvicorn | 0.55.0 | **Validé** | Installé et testé au M1 |
| Fournisseur IA | OpenCode Go Chat Completions | **Implémenté** | Adaptateur M4 ; test live non exécuté faute de clé |
| Modèle IA | `deepseek-v4.1-flash`, configurable | **Implémenté** | Métadonnées vérifiées le 30/11/2026 ; benchmark live à faire |
| Client HTTP IA | `httpx2` 2.16.2 | **Implémenté** | Transport async, timeout, sans retry |
| Sortie structurée | JSON + Pydantic strict ; `response_format` optionnel | **Implémenté** | JSON Schema non supposé ; test live `response_format` à faire |
| MCP SDK | `mcp` 2.3.0, `MCPServer`, stdio | **Validé** | API v2, `ToolAnnotations`, `ToolError` et client stdio testés au M5 |
| Tests | pytest 9.2.0, pytest-asyncio 1.5.0 | **Validé** | Installés et exécutés au M1 |
| Client de test | httpx2 2.16.2 | **Validé** | Starlette 1.10 déprécie httpx pour son TestClient |
| Qualité | Ruff 0.17.6, MyPy 2.4.1 | **Validé** | Installés et exécutés au M1 |
| PyYAML | 6.0.4 | **Validé** | Chargement et validation du catalogue au M3 |
| Moteur de règles | 8 règles, 5 statuts, relations explicites/implicites | **Validé** | Implémenté et testé au M3 |
| Quality gate | `CRITICAL` + `HIGH` bloquants dans la politique projet | **Validé** | Implémenté et testé au M3 |
| Docker | Image Python 3.13 + JRE 21 + war + règles | **Validé** | Image construite, lancée et testée aux M2/M3/M4 |
| GitLab CI | Pipeline complète | **En attente** | Runner/registry à confirmer au M7 ; ne bloque pas M1-M6 |
| Règles YAML enrichies | Métadonnées complètes | **Validé** | Demande explicite |
| IA opt-in | Désactivée par défaut | **Validé** | Implémenté au M4 |
| Appel direct sans agent | MVP | **Validé** | HTTP Chat Completions, sans framework d'agents |
| Comparaison déterministe | Ajout / suppression / modification | **Différé** | Non implémenté à ce stade |
| Stratégie de matching | `architecture.id`, puis identifiant Structurizr, puis clé naturelle ; `possible_renames` pour les cas ambigus | **Conçu** | Documentée en section 8 ; implémentation ultérieure |
| Endpoint REST `/compare` | Conçu | **Différé** | Parité REST / MCP / CLI prévue ; non implémenté |
| Appels IA réels | Aucun appel live exécuté | **Validé** | Mode mock pour M1-M4 ; test `live_ai` opt-in non exécuté faute de clé |
| Persistance | Aucune dans le MVP | **Validé** | Mission |
| Architecture Drift | Hors MVP, évolution prévue | **Validé** | Demande explicite |
| Agent utilisant MCP | Évolution future, non implémentée | **Validé** | Demande explicite |
| Licence | À définir | **En attente de décision** | Aucune licence appliquée |

---

## 13. Critères d'acceptation du MVP

| # | Critère | Milestone de vérification |
|---|---|---|
| 1 | Charger un workspace Structurizr DSL | M2 |
| 2 | Valider sa structure | M2 |
| 3 | Exécuter plusieurs règles de conformité | M3 |
| 4 | Identifier des violations dans un modèle non conforme | M3 |
| 5 | Obtenir une analyse qualitative via OpenCode Go / DeepSeek, ou le mock | M4 |
| 6 | Obtenir un rapport consolidé JSON/HTML | M6 |
| 7 | Exécuter le chargement, l'évaluation et l'analyse via MCP | M5 |
| 8 | Exécuter les contrôles déterministes dans GitLab CI/CD | M7 |
| 9 | Lancer l'ensemble localement avec une documentation claire | M1 → M6 |
| 10 | Exécuter tous les tests sans API externe | M1 → M6 |
| 11 | Comparer deux modèles de manière déterministe | Différé |

---

## 14. Exigences non fonctionnelles

- **Sécurité :** allowlist de chemins, subprocess sans shell, secrets en environnement, redaction, HTML échappé, MCP read-only.
- **Performance :** timeout Structurizr 60 s, timeout IA 300 s, budget de sortie IA 16 000 tokens, taille maximale du DSL, du JSON exporté et du contexte IA.
- **Observabilité :** fournisseur, modèle, version de prompt, durée, taille du contexte, usage de tokens, avertissements de contexte et de grounding. Aucune clé ni en-tête d'authentification.
- **Testabilité :** ports injectables, mode mock IA, fixtures de workspaces.
- **Reproductibilité :** `uv.lock`, version Structurizr épinglée, image Docker versionnée.
- **Portabilité :** Windows et Linux ; chemins avec espaces gérés par listes d'arguments.
- **Maintenabilité :** typage strict, Ruff, MyPy, tests, ADR.

---

## 15. Références

- [Architecture cible](../architecture/architecture.md)
- [Roadmap](../roadmap.md)
- [ADR](../decisions/)
- [CLAUDE.md](../../CLAUDE.md)
