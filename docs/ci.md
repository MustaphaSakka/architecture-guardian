# CI/CD GitLab — M8 Lot 0

## Portée

Le pipeline `.gitlab-ci.yml` couvre les contrôles déterministes et les builds.
Il ne contient **aucun appel IA** et ne dépend ni de Langfuse ni d’OpenCode Go.

Les évaluations IA (smoke MR, full nightly, baseline et quality gates) sont
prévues dans les lots suivants. Le stage `ai_eval` n’est pas encore déclaré.

Le runner d’évaluation expose déjà `--case-ids` et `--json-output` pour ces
futurs jobs, sans être appelé par le pipeline actuel.

## Stages et jobs

| Stage | Job | Rôle |
|---|---|---|
| `quality` | `quality:python` | Ruff, format, mypy |
| `quality` | `quality:frontend` | typecheck, lint, format check |
| `test` | `test:python-unit` | tests unitaires Python |
| `test` | `test:python-integration` | tests d’intégration avec Java 21 + WAR |
| `test` | `test:frontend` | Vitest |
| `build` | `build:frontend` | build Vite, artifact `frontend/dist/` |
| `build` | `build:backend` | build Docker **manuel et optionnel** |
| `deploy` | — | stage réservé, aucun job tant que l’environnement cible n’est pas connu |

## Prérequis

- Runner GitLab avec executor Docker.
- Accès réseau à PyPI, npm et au téléchargement du WAR Structurizr.
- Java 21 pour `test:python-integration` (installé par le job).
- Docker-in-Docker et un registry pour `build:backend` ; sans registry, le job
  est ignoré par les règles et reste manuel.
- Aucun secret n’est requis pour les jobs déterministes.

## Variables

Aucune variable IA/Langfuse n’est nécessaire en Lot 0. `GUARDIAN_AI_CAPTURE_RAW_RESPONSE`
est forcé à `false` dans le pipeline. Les variables GitLab de commit, branche,
pipeline et job sont lues par le runner d’évaluation lorsqu’elles existent.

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

`test:python-integration` installe `openjdk-21-jre-headless`, exécute
`python scripts/install_structurizr.py` puis `pytest -m integration`. Le WAR est
mis en cache sous `tools/structurizr/` ; il n’est jamais versionné.

## Limitations

- Aucun runner/registry GitLab n’a été vérifié dans cet environnement.
- Le job `build:backend` ne pousse pas l’image : la cible registry sera décidée
  dans un lot ultérieur.
- Aucun job de déploiement n’est défini.
- Les jobs d’évaluation IA et les quality gates seront ajoutés aux lots 2-4.
