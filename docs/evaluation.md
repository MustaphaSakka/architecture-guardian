# Évaluation automatisée de M4 avec Langfuse Datasets

## Objectif

Exécuter les cas du dataset Langfuse `architecture-guardian-evaluation-v1` sur le
véritable cas d'utilisation `AnalyzeArchitecture`, puis enregistrer les résultats
et les scores dans une expérience Langfuse.

Le module est un **driver d'évaluation** situé dans
`architecture_guardian/evaluation/`. Il peut importer Langfuse et les couches
applicatives, mais aucune couche métier ne l'importe.

## Utilisation

```bash
# Dry-run par défaut : lecture du dataset, validation, aucun appel IA.
GUARDIAN_LANGFUSE_ENABLED=true uv run architecture-guardian-eval

# Exécution réelle : nécessite une validation explicite.
GUARDIAN_LANGFUSE_ENABLED=true uv run architecture-guardian-eval --execute

# Juge optionnel, avec un modèle distinct si possible.
uv run architecture-guardian-eval --execute --judge \
  --judge-model <modele-juge>
```

Options : `--dataset`, `--execute`, `--judge`, `--judge-model`,
`--max-concurrency`, `--run-name`, `--relationship-descriptions include|omit`,
`--case-ids`, `--json-output`.

Le dry-run ne crée aucune expérience et n'appelle jamais le provider IA.

### Sélection de cas et rapport JSON

```bash
# Smoke local sur trois cas, avec rapport JSON
GUARDIAN_LANGFUSE_ENABLED=true uv run architecture-guardian-eval \
  --execute --max-concurrency 1 \
  --relationship-descriptions include \
  --case-ids M4-001,M4-003,M4-007 \
  --json-output reports/ai-eval-smoke.json
```

`--case-ids` valide les identifiants contre le dataset actif ; un identifiant
inconnu est refusé avant tout appel IA. Les cas invalides restent
`DATASET_INVALID`, ne sont jamais exécutés et sont exclus des dénominateurs.

`--json-output` produit un rapport stable `schema_version: "1.0"` avec dataset,
expérience Langfuse, métadonnées CI, configuration, métriques et dénominateurs,
compteurs et diagnostics par cas. Les métriques non calculables ont
`value: null` et une `reason` explicite (`denominator_zero`, `judge_disabled`).
Aucun secret, prompt ou réponse brute n’y figure.

Métadonnées GitHub Actions lues lorsqu’elles existent : `GITHUB_SHA`,
`GITHUB_HEAD_REF` / `GITHUB_REF_NAME`, `GITHUB_RUN_ID`, `GITHUB_JOB`. En local,
elles restent nulles ; l’exécution n’en dépend pas.

## Transformation du dataset

Le dataset utilise un double wrapping :

```text
item.input           = {"input": {...}}
item.expected_output = {"expected_output": {...}}
item.metadata        = {"metadata": {...}}
```

L’adapter accepte le wrapping observé et les valeurs déjà déballées.

### Données conservées pour M4

- `case_id` (identifiant technique du workspace) ;
- `architecture.elements` : `id`, `name`, `type` ;
- `architecture.relationships` : `source`, `destination`, `description`.

### Données exclues du contexte M4

- `description` du cas ;
- `scenario` ;
- `evaluation_context` ;
- `expected_output` et `expected_risks` ;
- `metadata`, y compris `evaluation_criteria`, `category` et `difficulty`.

Ces champs servent uniquement au matching et aux scores. Les descriptions
d’entrée décrivent souvent explicitement le défaut attendu ; les transmettre
rendrait l’évaluation triviale.

Les noms et descriptions d’éléments/relations sont conservés : ce sont des faits
structurels du modèle C4. Aucun attendu n’est injecté dans le modèle.

### Descriptions de relations — configurations A et B

Deux configurations sont disponibles :

| Mode | Commande | Effet |
|---|---|---|
| **B — référence** | `--relationship-descriptions include` (défaut) | Conserve les descriptions de relations. |
| **A — contrôle de biais** | `--relationship-descriptions omit` | Vide les descriptions de relations. |

Décision : **B est la configuration de référence**, car une description de
relation peut être une information architecturale légitime (protocole,
synchronisme, rôle métier). La configuration A reste disponible pour mesurer
l’effet des libellés sur les scores.

Conséquences documentées :

- M4-001 et M4-002 contiennent des formulations comme « accède directement » ;
  elles peuvent faciliter la détection. Ces cas doivent être interprétés avec
  prudence en mode B.
- M4-006 (dépendances synchrones) et M4-010 (relation non documentée) dépendent
  directement des descriptions. En mode A, ces risques deviennent
  partiellement ou totalement indémontrables : ils ne doivent pas être lus comme
  des échecs purs de M4.
- Aucune anonymisation automatique des noms d’éléments n’est appliquée. Les noms
  du dataset (`Fournisseur Paiement Externe`, `Service Authentification`,
  `Base de données`) sont des libellés C4 légitimes ; ils ne contiennent pas de
  conclusion explicite du type `DirectDatabaseAccessPortal`.

### Mapping des types

| Dataset | Domaine |
|---|---|
| `Person` | `PERSON` |
| `Software System` | `SOFTWARE_SYSTEM` |
| `Container` | `CONTAINER` |
| `Database` | `CONTAINER`, technologie `Database` |
| `Component` | `COMPONENT`, parent container requis |

Les containers et bases de données sans parent sont rattachés à un software
system synthétique `__dataset_root__`, nécessaire aux invariants du domaine.
Aucun élément référencé mais non déclaré n’est inventé : le cas est marqué
`DATASET_INVALID`.

### Contexte M3 synthétique

M4 exige un `EvaluationReport`. L’adapter produit un rapport M3 vide :

- `results=()`, `summary` à zéro ;
- quality gate `PASS` ;
- statut global `NOT_APPLICABLE`.

M4 est donc évalué sur ses observations du modèle C4, sans résultats M3
artificiels ni fuite des attentes.

## Qualité des cas du dataset

| Cas | Risque attendu | Démonstration |
|---|---|---|
| M4-001 | Accès direct DB | Structure directe `portal → database` ; description « accède directement » facilitante. |
| M4-002 | Absence de couche API | Clients systèmes → container/DB sans API ; descriptions facilitantes. |
| M4-003 | Dépendance circulaire | Cycle structurel `billing ↔ orders` ; démontré. |
| M4-004 | Responsabilités concentrées | **Invalide** : `crm`, `billing`, `stock` non déclarés. |
| M4-005 | Authentification non documentée | Absence d’élément/flux d’auth ; documentaire, pas une preuve d’absence réelle. |
| M4-006 | Dépendances synchrones | Chaîne structurelle ; le caractère synchrone dépend des descriptions. |
| M4-007 | Aucun risque | Architecture en couches ; cas négatif de référence. |
| M4-008 | Point unique de défaillance | Deux dépendances vers `auth` unique ; démontré. |
| M4-009 | Fournisseur externe unique | Dépendance unique vers un système externe ; criticité surtout portée par la description. |
| M4-010 | Relation non documentée | Description vide ; le contraste avec les autres relations est nécessaire. |

Les cas M4-005, M4-006 et M4-009 doivent être lus avec prudence : risque
**plausible** ou **insuffisamment démontré**, pas nécessairement vérité absolue.
M4-004 reste invalide et n’est jamais exécuté.

## Métriques

| Métrique | Définition |
|---|---|
| `risk_detection_rate` | Recall : risques attendus appariés / risques attendus. |
| `severity_accuracy` | Sévérités exactes / risques appariés. |
| `evidence_grounding` | Risques appariés `grounded` avec références valides / risques appariés. |
| `false_discovery_rate` | Risques produits non appariés / risques produits. |
| `completion_rate` | Cas `COMPLETED` / cas totaux. |
| `failed_cases` | Cas non `COMPLETED` ou `DATASET_INVALID`. |
| `recommendation_quality` | Moyenne 1–5 du juge, uniquement si `--judge` est actif. |

Règles des dénominateurs :

- métrique dont le dénominateur est nul → **N/A**, jamais `0` artificiel ;
- les cas non `COMPLETED` sont exclus des dénominateurs de qualité mais comptent
  dans `completion_rate` ;
- `false_discovery_rate` remplace `false_positive_rate` : la définition
  statistique complète de ce dernier n’est pas implémentée.

### Matching déterministe

Le matching normalise accents, casse et ponctuation, puis combine :

- recouvrement des tokens du titre attendu ;
- mots-clés de catégorie/scénario ;
- recouvrement des preuves (IDs d’éléments, paires source→destination, textes).

Appariement glouton un-à-un, seuil `0.35`. Ce seuil est heuristique et documenté
comme tel.

### Diagnostic des échecs fournisseur

Les résultats d’expérience conservent `error_type`, `validation_stage`,
`invalid_fields`, `diagnostic_code`, `finish_reason`, `content_characters` et
`max_output_tokens`. Un `AI_INVALID_RESPONSE` indique désormais si l’échec vient
du schéma (`schema`) ou du domaine (`domain`) et quels champs sont concernés,
sans exposer les valeurs, le prompt ni la réponse brute.

## LLM-as-a-Judge

Le juge est **désactivé par défaut**. Il nécessite `--judge` et
`GUARDIAN_EVAL_JUDGE_MODEL` (ou `--judge-model`).

- grille explicite 1–5 ;
- justification obligatoire ;
- modèle et version du prompt enregistrés dans le score ;
- aucune architecture complète transmise ;
- si le modèle du juge est identique au modèle testé, un avertissement est émis ;
- en cas d’échec du juge, la métrique est absente, jamais inventée.

## Configuration

```dotenv
GUARDIAN_EVAL_DATASET_NAME=architecture-guardian-evaluation-v1
GUARDIAN_EVAL_MAX_CONCURRENCY=1
GUARDIAN_EVAL_INCLUDE_RELATIONSHIP_DESCRIPTIONS=true
GUARDIAN_EVAL_JUDGE_MODEL=
GUARDIAN_EVAL_JUDGE_PROMPT_VERSION=judge-v1
GUARDIAN_EVAL_JUDGE_MAX_OUTPUT_TOKENS=1024
```

## Limites connues

- Le cas `M4-004` référence `crm`, `billing` et `stock` sans les déclarer. Le
  dry-run le signale `DATASET_INVALID` ; aucun appel IA n’est effectué, il est
  exclu des dénominateurs de qualité et reste visible dans le rapport. Le
  dataset n’est pas modifié.
- Les modèles synthétiques sont volontairement minimaux (pas de descriptions,
  technologies ou propriétés). M4 peut manquer de contexte.
- En mode A, M4-006 et M4-010 deviennent indémontrables ; en mode B, M4-001 et
  M4-002 sont facilités par les descriptions. Aucune conclusion ne doit être
  tirée d’un seul mode.
- La comparaison de runs se fait dans l’UI Langfuse, sur le même dataset, via
  des `run_name` différents.
- Aucune anonymisation automatique des noms d’éléments n’est appliquée.
- Aucun run réel n’est lancé sans `--execute`.
