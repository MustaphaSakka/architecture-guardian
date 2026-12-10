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
`--max-concurrency`, `--run-name`.

Le dry-run ne crée aucune expérience et n'appelle jamais le provider IA.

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
GUARDIAN_EVAL_JUDGE_MODEL=
GUARDIAN_EVAL_JUDGE_PROMPT_VERSION=judge-v1
GUARDIAN_EVAL_JUDGE_MAX_OUTPUT_TOKENS=1024
```

## Limites connues

- Le cas `M4-004` référence `crm`, `billing` et `stock` sans les déclarer. Le
  dry-run le signale `DATASET_INVALID` ; le dataset n’est pas modifié.
- Les modèles synthétiques sont volontairement minimaux (pas de descriptions,
  technologies ou propriétés). M4 peut manquer de contexte.
- La comparaison de runs se fait dans l’UI Langfuse, sur le même dataset, via
  des `run_name` différents.
- Aucun run réel n’est lancé sans `--execute`.
