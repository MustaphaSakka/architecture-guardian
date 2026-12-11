# CI/CD GitHub Actions — M8 Lot 0

## Portée

Le workflow `.github/workflows/ci.yml` couvre les contrôles déterministes et les
builds. Il ne contient **aucun appel IA** et ne dépend ni de Langfuse ni
d’OpenCode Go.

Les évaluations IA (smoke PR, full planifié, baseline et quality gates) sont
prévues dans les lots suivants. Elles ne sont pas encore déclenchées par le
workflow.

Le runner d’évaluation expose déjà `--case-ids` et `--json-output` pour ces
futurs jobs.

## Déclencheurs

- `push` sur `main` ;
- `pull_request` vers `main` ;
- `workflow_dispatch` pour un lancement manuel.

Le workflow utilise `concurrency` avec annulation des exécutions obsolètes et
`permissions: contents: read`. Aucune permission d’écriture n’est accordée.
`pull_request_target` n’est pas utilisé.

## Jobs

| Job | Rôle | Dépendances |
|---|---|---|
| `quality-python` | Ruff check, format check, mypy | — |
| `quality-frontend` | typecheck, lint, format check | — |
| `test-python-unit` | tests unitaires sans IA/Langfuse | — |
| `test-python-integration` | tests d’intégration Java 21 + WAR | — |
| `test-frontend` | Vitest | — |
| `build-frontend` | build Vite, artifact `frontend-dist` | quality/test frontend |
| `build-backend` | build Docker manuel, sans push | quality et tests Python |

## Artifacts

- `frontend-dist` : `frontend/dist/`, rétention 7 jours.
- Aucun artifact de secret, de prompt ou de réponse IA.

## Build backend optionnel

Le build Docker n’est pas automatique. Il s’exécute uniquement via
`workflow_dispatch` avec l’entrée `build_backend: true`, après les contrôles
Python. Il construit `architecture-guardian:ci` localement et **ne pousse aucune
image**. Aucun registry n’est requis.

## Prérequis

- Runner GitHub Actions `ubuntu-latest`.
- Réseau vers PyPI, npm et le téléchargement du WAR Structurizr.
- Java 21 installé par le job d’intégration.
- Docker disponible sur `ubuntu-latest` pour le build backend manuel.

## Variables

Le workflow force `GUARDIAN_AI_ENABLED=false`,
`GUARDIAN_LANGFUSE_ENABLED=false` et
`GUARDIAN_AI_CAPTURE_RAW_RESPONSE=false`. Aucun secret IA/Langfuse n’est requis
pour les jobs déterministes.

## Métadonnées CI

Le runner d’évaluation lit, lorsqu’elles existent :

| Champ JSON | Variable GitHub Actions |
|---|---|
| `commit_sha` | `GITHUB_SHA` |
| `branch` | `GITHUB_HEAD_REF` puis `GITHUB_REF_NAME` |
| `pipeline_id` | `GITHUB_RUN_ID` |
| `job_id` | `GITHUB_JOB` |

En local, ces champs restent nuls dans le JSON et vides dans les métadonnées de
l’expérience Langfuse.

## Commandes locales équivalentes

```bash
uv sync --all-groups
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
uv run pytest -m "not integration"
uv run pytest -m integration
```

Frontend :

```bash
cd frontend
npm ci
npm run typecheck
npm run lint
npm run format:check
npm test
npm run build
```

## Intégration Java et Structurizr

Le job `test-python-integration` installe `openjdk-21-jre-headless`, met en
cache `tools/structurizr/`, exécute `python scripts/install_structurizr.py`
puis `uv run pytest -m integration`. Le WAR n’est jamais versionné.

## Limites

- Le workflow n’a pas été exécuté sur GitHub Actions dans cet environnement.
- Les versions d’actions utilisées sont épinglées par tag majeur
  (`actions/checkout@v4`, `actions/setup-python@v5`, `actions/setup-node@v4`,
  `actions/cache@v4`, `actions/upload-artifact@v4`).
- Aucun job de déploiement, de publication d’image ou d’évaluation IA n’est
  défini.
