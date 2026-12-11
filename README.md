# Architecture Guardian

**Architecture as Code & AI — POC de gouvernance architecturale**

Architecture Guardian analyse un modèle d'architecture C4 décrit en Structurizr DSL, exécute des règles de conformité déterministes, produit un rapport exploitable et propose une analyse qualitative optionnelle via OpenCode Go et DeepSeek V4.1 Flash.

> **Statut :** Milestone 7 — interface web Vue.js 3 + TypeScript réalisée et validée techniquement ; **validation utilisateur finale en attente**.
> Le socle fonctionnel M1–M6 reste inchangé : chargement du workspace DSL, mapping C4, catalogue YAML de règles, quality gate, analyse qualitative séparée, REST, MCP et CLI. Le contrat REST passe toutefois en `schema_version` 1.1 de façon additive, pour exposer les éléments et relations C4 nécessaires au frontend. Le frontend couvre le Dashboard, le chargement et l'exploration C4, M3, M4 et le rapport consolidé JSON/Markdown. Il consomme uniquement l'API REST et ne duplique aucune règle métier.
>
> **Limites de validation :** le test live OpenCode Go n'a pas été exécuté faute de clé `OPENCODE_API_KEY` ; le mode mock est la référence reproductible. Les contrôles d'accessibilité automatisés (axe-core) sont passés, mais les vérifications manuelles RGAA (contrastes, zoom/reflow, lecteur d'écran) restent à faire.

---

## 1. Vision

Un architecte doit pouvoir répondre rapidement à trois questions :

1. Le modèle d'architecture est-il valide et conforme aux standards de l'organisation ?
2. Quels sont les risques structurels, les dépendances interdites ou les informations manquantes ?
3. Que recommander pour améliorer l'architecture, sans automatiser la décision architecturale ?

Architecture Guardian répond à ces questions avec deux moteurs complémentaires :

- un **moteur de règles déterministe**, reproductible et auditable ;
- une **analyse IA consultative**, activée explicitement, qui explique et recommande sans jamais remplacer les contrôles déterministes.

L'analyse IA utilise OpenCode Go (Chat Completions compatible OpenAI) avec le modèle `deepseek-v4.1-flash`. Le fournisseur et le modèle sont configurables ; aucun SDK Anthropic n'est utilisé.

Le modèle d'architecture versionné dans Git est la **source de vérité**. L'IA ne doit jamais inventer de composants, de relations ou de propriétés absents du modèle.

---

## 2. Principes non négociables

- **Déterministe d'abord** : les contrôles de conformité sont exécutés par un moteur de règles classique.
- **IA consultative** : l'IA ne bloque jamais une pipeline et ne prend jamais de décision architecturale.
- **Architecture hexagonale** : le domaine ne dépend d'aucun framework, ni de Structurizr, ni d'OpenCode Go, ni de MCP.
- **Une seule logique métier** : REST, MCP et CLI appellent les mêmes cas d'utilisation ; l'interface web M7 consomme REST.
- **Traçabilité** : chaque violation, recommandation et analyse doit pouvoir être reliée au modèle, à une règle ou à une source identifiée.
- **Sécurité par conception** : pas d'accès arbitraire aux fichiers, pas de shell, pas de secret dans les logs ou les rapports.
- **Pas de complexité prématurée** : pas de framework d'agents, pas de base de données, pas d'abstraction sans besoin démontré.

---

## 3. Périmètre du MVP

| # | Fonctionnalité | Description | Statut réel |
|---|---|---|---|
| 1 | Chargement Structurizr | Validation du DSL et export JSON via l'outil officiel Structurizr | **Implémenté et validé** (M2) |
| 2 | Modèle C4 interne | Conversion du JSON Structurizr en modèle indépendant de l'outil | **Implémenté et validé** (M2) |
| 3 | Moteur de règles | Règles YAML, exécution déterministe, statuts et sévérités | **Implémenté et validé** (M3) |
| 4 | Reporting JSON/Markdown | Rapport canonique versionné et rapport lisible, sans second modèle métier | **Implémenté et validé** (M6 ; contrat 1.1 au M7) |
| 5 | Analyse IA optionnelle | Appel OpenCode Go structuré, JSON validé par Pydantic, avec modes mock et désactivé | **Implémenté** ; mock et désactivé validés, **live non exécuté** (M4) |
| 6 | Serveur MCP | Outils lecture/analyse réutilisant les cas d'utilisation | **Implémenté et validé** (M5, stdio) |
| 7 | API REST et CLI | Exposition des mêmes cas d'utilisation, sans logique métier dupliquée | **Implémenté et validé** (M6) |
| 8 | Interface web | Consultation et pilotage via Vue.js 3, REST uniquement | **Implémenté et validé techniquement** ; validation utilisateur en attente (M7) |
| 9 | GitHub Actions CI/CD | Lint, tests, validation, rapport et quality gates | **Lot 0/1 livrés** ; validation GitHub en attente (M8) |

Une fonctionnalité est indiquée **validée** uniquement lorsqu'elle a été exécutée et vérifiée. Une fonctionnalité planifiée n'est jamais présentée comme disponible.

### Hors périmètre du MVP

- **Architecture Drift** : comparaison entre l'architecture déclarée et l'implémentation réelle (code, configuration, infrastructure).
- **Agent IA autonome** utilisant des outils MCP.
- **Persistance en base de données**.
- Détection sémantique complexe des changements entre deux modèles.

Ces évolutions sont documentées dans la roadmap et ne doivent pas être anticipées par des choix de conception bloquants.

---

## 4. Architecture en un coup d'œil

```text
Navigateur → Interface web Vue (M7)
                    │ REST
                    ▼
Interfaces (REST, MCP, CLI)
        │
        ▼
Application (use cases, ports, services)
        │
        ▼
Domaine (modèle C4, règles, analyse, rapport)
        ▲
        │ implémente les ports
Infrastructure (Structurizr, YAML, OpenCode Go, reporting, config)
```

Règles de dépendance :

- Le **domaine** n'utilise que la bibliothèque standard Python.
- L'**application** dépend du domaine et définit les ports.
- L'**infrastructure** implémente les ports.
- Les **interfaces** appellent les cas d'utilisation, sans logique métier.
- Le **bootstrap** assemble les dépendances.

Voir [docs/architecture/architecture.md](docs/architecture/architecture.md) pour les diagrammes C4 et le détail des flux.

### Socle backend M1–M6

```text
src/architecture_guardian/
├── domain/
│   ├── diagnostics.py         # diagnostics M2
│   ├── model/                 # modèle C4 interne, sans dépendance Structurizr
│   ├── rules/                 # règles, résultats, moteur, quality gate
│   └── analysis/              # rapport qualitatif, risques, preuves, statuts M4
├── application/
│   ├── dto.py
│   ├── ports/                 # ArchitectureLoader, RuleCatalogLoader, provider IA, ReportRenderer
│   ├── services/              # QualityGateEvaluator, contexte sûr, grounding
│   ├── reporting/             # ReportDocument, ReportBuilder, ReportService
│   └── use_cases/             # LoadArchitecture, EvaluateArchitecture, AnalyzeArchitecture
├── infrastructure/
│   ├── config/settings.py
│   ├── logging/
│   ├── structurizr/           # WAR, subprocess, JSON mapper, intégrité
│   ├── rules/                 # YAML, Pydantic, registre, évaluateurs
│   ├── ai/                    # OpenCode Go, mock, désactivé, schémas, prompts
│   └── reporting/             # sérialisation, renderers JSON et Markdown
├── interfaces/
│   ├── rest/                  # FastAPI health + routes /api/v1/architectures
│   ├── mcp/                   # serveur MCP stdio, schémas, handlers
│   └── cli/                   # argparse, commandes load/evaluate/analyze
├── bootstrap/                 # composition root (REST, MCP, CLI, reporting)
├── main.py                    # entrée ASGI
└── mcp_server.py              # entrée MCP stdio

rules/
├── quality-gate.yaml
├── security.yaml
├── technologies.yaml
├── architecture.yaml
├── communication.yaml
└── documentation.yaml

architecture/
├── workspace.dsl
└── examples/                  # conforme, non conforme, incomplet, minimal, invalide

scripts/
├── install_structurizr.py
├── smoke_load.py
├── evaluate_architecture.py   # démonstration M3
├── analyze_architecture.py    # démonstration M3 + M4
└── report_serialization.py    # sérialisation de présentation partagée
```

### Interface web M7

```text
frontend/
├── src/app/                  # application, router
├── src/components/           # layout, common, architecture, evaluation, analysis, reporting
├── src/composables/          # chargement, évaluation, analyse, santé backend
├── src/features/             # transformations de présentation et filtres
├── src/services/api/         # client REST (fetch natif)
├── src/services/reporting/   # export JSON/Markdown produit par le backend
├── src/stores/session.ts     # état de session Pinia, sans persistance
├── src/views/                # Dashboard, Architecture, Évaluation, Analyse, Rapport
└── tests/                    # tests unitaires, composants, vues, accessibilité
```

Le frontend appelle uniquement `/api/v1/architectures` et `/health`. Il ne recalcule ni
règle, ni statut, ni Quality Gate, et ne reconstruit jamais le rapport Markdown.

### Interfaces

REST, MCP et CLI exposent les mêmes use cases, sans duplication de logique métier. Le serveur MCP est opérationnel au M5 ; REST, la CLI et le reporting JSON/Markdown le sont au M6 ; l'interface web M7 consomme REST via Nginx en same-origin.

| Interface | Contrats |
|---|---|
| REST M1 | `GET /health` (canonique), `GET /api/v1/health` (alias M0) |
| REST M6 | `POST /api/v1/architectures/load`, `/evaluate`, `/analyze` ; `?format=json|markdown` |
| MCP M5 | `load_architecture`, `evaluate_architecture`, `analyze_architecture` (stdio) |
| CLI M6 | `load`, `evaluate`, `analyze --no-ai`, `--format markdown|json` |
| Web M7 | Dashboard, Architecture, Évaluation, Analyse, Rapport ; REST uniquement |

Les outils MCP livrés au M5 et les interfaces M6 réutilisent `LoadArchitecture`, `EvaluateArchitecture` et `AnalyzeArchitecture`. `get_analysis_report` n'est pas exposé faute de persistance ; `compare_architectures` et `/compare` restent des évolutions ultérieures. `/rules` n'est pas implémenté en M6.

---

## 5. Stack technique et statut des décisions

Versions vérifiées sur PyPI et la documentation officielle le **29/11/2026**. Les métadonnées OpenCode Go ont été vérifiées le **30/11/2026**. Les installations et les tests hors réseau M1 à M7 ont été exécutés.

| Sujet | Choix cible | Statut |
|---|---|---|
| Langage | Python 3.13 | **Validé** |
| Gestion dépendances | `uv` + `uv.lock` | **Validé** |
| API | FastAPI 0.165.0 | **Validé** (installé et testé M1) |
| Validation | Pydantic 2.14.4 | **Validé** (installé et testé M1) |
| Configuration | pydantic-settings 2.16.3 | **Validé** (installé et testé M1) |
| IA | OpenCode Go Chat Completions, `deepseek-v4.1-flash`, modèle/URL configurables | **Implémenté** (M4) ; live non exécuté, mode mock validé |
| Client HTTP | httpx2 2.16.2 (runtime) | **Validé** (M4, transport sans retry) |
| MCP | SDK `mcp` 2.3.0, `MCPServer`, transport stdio | **Validé** (M5, client stdio réel) |
| CLI | `argparse` (stdlib), entry point `architecture-guardian` | **Validé** (M6) |
| Reporting | JSON `schema_version` 1.1 + Markdown, sans dépendance | **Validé** (M6, contrat 1.1 au M7) |
| Frontend | Vue.js 3.5, TypeScript 5.9 strict, Vite 8 | **Validé techniquement** (M7) ; validation utilisateur en attente |
| État frontend | Pinia 3, Vue Router 4 | **Validé techniquement** (M7) |
| UI | Tailwind CSS 4, composants natifs, Lucide | **Validé techniquement** (M7) |
| Tests frontend | Vitest 5, Vue Test Utils, axe-core | **Validé techniquement** (M7) ; audit RGAA manuel à faire |
| Serving frontend | Nginx same-origin, proxy `/api` et `/health` | **Validé techniquement** (M7) |
| Architecture as Code | Structurizr 2026.09.19 — WAR SHA-256 `AC1A2806…90F1` | **Validé** (validate, export et mapping testés M2) |
| Runtime Structurizr | Java 27 local, Java 21 dans Docker | **Validé** (M2) |
| Mapping JSON | JSON Structurizr → modèle C4 interne | **Validé** (M2) |
| Règles YAML | PyYAML 6.0.4 + validation Pydantic | **Validé** (M3) |
| Moteur de règles | 8 règles, 5 statuts, relations explicites/implicites | **Validé** (M3) |
| Quality gate | CRITICAL/HIGH bloquants, INCONCLUSIVE advisory | **Validé** (M3) |
| Tests | pytest 9.2.0, pytest-asyncio 1.5.0, marqueur `live_ai` | **Validé** (M1 à M7 hors live ; backend 258 passed, 2 skipped) |
| Client de test | httpx2 2.16.2 | **Validé** |
| Qualité | Ruff 0.17.6, MyPy 2.4.1 | **Validé** (M1 à M6) ; frontend M7 : typecheck, ESLint, Prettier |
| Conteneurisation | Docker — backend Python 3.13 + JRE 21 + WAR + MCP + CLI ; web Nginx | **Validé** (M2 à M7) |
| CI/CD | GitHub Actions | **Lot 0/1 livrés** (M8) ; build backend optionnel, exécution GitHub à vérifier |
| Comparaison | Diff déterministe + `/compare` REST/MCP/CLI | **Différé** ; non implémenté |

---

## 6. Documentation

| Document | Contenu |
|---|---|
| [CLAUDE.md](CLAUDE.md) | Instructions permanentes pour Claude Code |
| [LICENSE](LICENSE) | Apache License 2.0 — texte officiel et mention de copyright |
| [docs/architecture/architecture.md](docs/architecture/architecture.md) | Architecture logicielle, diagrammes C4, flux et extensions |
| [docs/specifications/mvp.md](docs/specifications/mvp.md) | Périmètre fonctionnel et technique du MVP |
| [docs/rules.md](docs/rules.md) | Format YAML, catalogue, statuts, quality gate et extension |
| [docs/ai-analysis.md](docs/ai-analysis.md) | Analyse IA optionnelle, OpenCode Go, contexte sûr, grounding et limites |
| [docs/mcp.md](docs/mcp.md) | Serveur MCP stdio, outils, configuration Claude Code, sécurité et limites |
| [docs/rest-api.md](docs/rest-api.md) | API REST M6, contrats, erreurs, exemples et sécurité |
| [docs/cli.md](docs/cli.md) | CLI M6, commandes, formats et codes de sortie |
| [docs/reporting.md](docs/reporting.md) | Contrat JSON, rendu Markdown, séparation M3/M4 |
| [docs/frontend.md](docs/frontend.md) | Interface web M7, routes, état, reporting, tests et Docker |
| [docs/evaluation.md](docs/evaluation.md) | Évaluation automatisée de M4 avec Langfuse Datasets |
| [docs/ci.md](docs/ci.md) | Workflow GitHub Actions, contrôles déterministes et prérequis |
| [docs/roadmap.md](docs/roadmap.md) | Roadmap M0 à M9 et évolutions hors MVP |
| [docs/decisions/](docs/decisions/) | Architecture Decision Records, dont [ADR-013 — interface web M7](docs/decisions/ADR-013-interface-web-m7.md) et [ADR-015 — évaluation Langfuse](docs/decisions/ADR-015-evaluation-langfuse-datasets.md) |

---

## 7. Démarrage

### Prérequis

- Python 3.13 — `uv` peut l'installer.
- `uv` 0.13.10 ou supérieur.
- Java 21+ pour Structurizr — Java 27 testé localement, Java 21 dans Docker.
- Docker pour construire et tester l'image applicative.
- Aucune clé API requise pour M1-M3, ni pour M4 en mode désactivé ou mock.
- `OPENCODE_API_KEY` uniquement pour une analyse live OpenCode Go.

### Installation

```powershell
# Windows — testé
winget install --id astral-sh.uv -e --accept-package-agreements --accept-source-agreements
```

Ouvrir un nouveau terminal pour actualiser le `PATH`, puis :

```powershell
uv python install 3.13
uv sync --all-groups
```

`uv.lock` verrouille les dépendances. Copier éventuellement `.env.example` vers `.env` pour ajuster la configuration locale ; ne jamais commiter `.env`.

### Installation de Structurizr

```powershell
uv run python scripts/install_structurizr.py
```

Le script télécharge le WAR officiel `structurizr-2026.09.19.war` depuis l'URL épinglée, vérifie son SHA-256 (`AC1A2806E246364B88261A542A36CA7F3006EF48E5DE68830AFA8672F58690F1`) et l'installe dans `tools/structurizr/`, répertoire ignoré par Git. Le WAR n'est jamais versionné.

### Chargement d'un workspace

```powershell
uv run python scripts/smoke_load.py workspace.dsl
```

Le script technique utilise le vrai use case `LoadArchitecture` : validation Structurizr, export JSON, mapping vers le modèle C4 interne, puis résumé JSON avec diagnostics.

```powershell
# Exemple conforme
uv run python scripts/smoke_load.py examples/interventions-compliant.dsl

# Exemple incomplet : diagnostics attendus
uv run python scripts/smoke_load.py examples/interventions-incomplete.dsl

# DSL invalide : code DSL_VALIDATION_FAILED attendu
uv run python scripts/smoke_load.py examples/invalid.dsl
```

### Évaluation d'une architecture

```powershell
uv run python scripts/evaluate_architecture.py workspace.dsl
```

Le script technique exécute le use case `EvaluateArchitecture` : chargement M2, catalogue `rules/`, évaluation déterministe, quality gate et rapport JSON sur `stdout`. Il retourne `0` si le gate passe, `1` sinon.

```powershell
uv run python scripts/evaluate_architecture.py examples/interventions-compliant.dsl
uv run python scripts/evaluate_architecture.py examples/interventions-incomplete.dsl
uv run python scripts/evaluate_architecture.py examples/interventions-non-compliant.dsl
uv run python scripts/evaluate_architecture.py examples/interventions-minimal.dsl
```

Le catalogue, les statuts, les sévérités, le format YAML et le quality gate sont documentés dans [docs/rules.md](docs/rules.md).

### Analyse IA optionnelle

L'IA est **désactivée par défaut**. Le script charge le workspace (M2), exécute M3, puis M4 avec le rapport M3. Il affiche les deux rapports séparément et vérifie que le rapport M3 et le quality gate sont inchangés.

```powershell
# Mode désactivé : M4 retourne SKIPPED / AI_DISABLED
uv run python scripts/analyze_architecture.py workspace.dsl

# Mode mock déterministe, sans clé et sans réseau
uv run python scripts/analyze_architecture.py workspace.dsl --mock
uv run python scripts/analyze_architecture.py examples/interventions-non-compliant.dsl --mock
```

Le workspace complet est relativement sain : le mock ne dérive aucun risque. L'exemple non conforme produit cinq risques et cinq recommandations dérivés des échecs M3.

Pour une analyse OpenCode Go réelle :

```powershell
$env:GUARDIAN_AI_ENABLED = "true"
$env:GUARDIAN_AI_PROVIDER = "opencode_go"
$env:OPENCODE_API_KEY = "<clé non commitée>"
uv run python scripts/analyze_architecture.py examples/interventions-non-compliant.dsl
```

Le fournisseur, le modèle, l'URL de base, les limites de contexte et de tokens sont configurables dans `.env`. Ne jamais commiter `.env` ni une clé API. Voir [docs/ai-analysis.md](docs/ai-analysis.md).

### Serveur MCP

Le serveur MCP expose les cas d'utilisation M2, M3 et M4 via le SDK officiel `mcp` 2.3.0, en transport **stdio**.

```powershell
uv run python -m architecture_guardian.interfaces.mcp
```

Alias :

```powershell
uv run python -m architecture_guardian.mcp_server
```

Outils exposés :

- `load_architecture(workspace_path)` : chargement, validation et résumé C4 ;
- `evaluate_architecture(workspace_path)` : règles M3 et quality gate ;
- `analyze_architecture(workspace_path, enable_ai=None)` : M3 + M4 optionnel, sans modification de M3.

Configuration Claude Code (`.mcp.json`) :

```json
{
  "mcpServers": {
    "architecture-guardian": {
      "type": "stdio",
      "command": "uv",
      "args": [
        "--directory",
        "${CLAUDE_PROJECT_DIR:-.}",
        "run",
        "python",
        "-m",
        "architecture_guardian.interfaces.mcp"
      ],
      "env": {
        "GUARDIAN_AI_ENABLED": "false"
      },
      "timeout": 600000
    }
  }
}
```

Le serveur est read-only, valide les chemins via M2 et n'expose aucun outil d'écriture. `get_analysis_report` n'est pas disponible faute de persistance. Voir [docs/mcp.md](docs/mcp.md).

Exemple de demande dans Claude Code :

> Charge `workspace.dsl` avec `load_architecture`, exécute `evaluate_architecture`, puis lance `analyze_architecture` avec `enable_ai=false`. Résume séparément les résultats M3 et M4 et indique si le quality gate est PASS ou FAIL.

### CLI

La CLI `architecture-guardian` utilise `argparse` et réutilise les mêmes use cases. Le
rapport est écrit sur `stdout`, les logs sur `stderr`.

```powershell
uv run architecture-guardian load workspace.dsl
uv run architecture-guardian evaluate workspace.dsl
uv run architecture-guardian analyze workspace.dsl
uv run architecture-guardian analyze workspace.dsl --no-ai

# Rapports JSON exploitables par la CI
uv run architecture-guardian evaluate workspace.dsl --format json
uv run architecture-guardian analyze workspace.dsl --no-ai --format json
```

Codes de sortie : `0` succès / Gate PASS, `1` Gate FAIL, `2` usage ou validation,
`3` erreur technique. Une erreur M4 ne change pas le code de sortie.

Documentation détaillée : [docs/cli.md](docs/cli.md).

### API REST M6

Les routes métier sont disponibles sous `/api/v1/architectures` :

- `POST /load` ;
- `POST /evaluate` ;
- `POST /analyze`.

Le corps contient un chemin logique relatif à `architecture/` :

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/api/v1/architectures/evaluate `
  -ContentType application/json `
  -Body '{"workspace_path":"workspace.dsl"}'
```

Pour l'analyse avec M4 désactivé :

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/api/v1/architectures/analyze `
  -ContentType application/json `
  -Body '{"workspace_path":"workspace.dsl","enable_ai":false}'
```

Pour un rapport Markdown, ajouter `?format=markdown`. Un Gate `FAIL` reste en HTTP 200 ;
il est indiqué dans `deterministic_validation.quality_gate.status`. Documentation
détaillée : [docs/rest-api.md](docs/rest-api.md).

### Lancement local

```powershell
uv run uvicorn architecture_guardian.main:app --reload --host 127.0.0.1 --port 8000
```

### Interface web M7

Le backend doit être démarré sur `127.0.0.1:8000`. Dans un second terminal :

```powershell
cd frontend
npm install
npm run dev
```

Vite sert l'interface sur `http://127.0.0.1:5173` et proxyfie `/api` et `/health` vers le
backend. Aucune CORS n'est nécessaire. `VITE_API_BASE_URL` est vide par défaut (même
origine) et ne doit jamais contenir de secret.

Parcours : Dashboard → Architecture (chargement, exploration C4) → Évaluation M3 →
Analyse M4 → Rapport (`/report`, export JSON/Markdown généré par le backend).

Commandes de vérification frontend :

```powershell
cd frontend
npm run typecheck
npm run lint
npm run format:check
npm test
npm run build
```

Résultat vérifié : 54 fichiers de test et 244 tests réussis. Documentation détaillée :
[docs/frontend.md](docs/frontend.md).

### Health check

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
# ou
curl.exe http://127.0.0.1:8000/health
```

Réponse réelle :

```json
{
  "status": "ok",
  "application": "architecture-guardian",
  "version": "0.1.0",
  "environment": "development"
}
```

`GET /api/v1/health` est conservé comme alias du contrat M0 et retourne la même réponse.

### Docker

```powershell
docker build -t architecture-guardian:local .
docker run --rm -p 127.0.0.1:8000:8000 architecture-guardian:local
docker compose up --build
```

L'image backend contient Python 3.13, Java 21, le WAR vérifié, les règles YAML, l'application, la CLI et le serveur MCP. Elle s'exécute avec l'utilisateur non-root `guardian`, expose `GET /health` et possède un healthcheck Docker. Taille observée : environ 1,1 Go (WAR, JRE, MCP et CLI inclus). Les tags `architecture-guardian:m6` et `architecture-guardian:m7-backend` ont également été construits et testés ; le tag est libre.

`docker compose up --build` démarre également le service `web` M7 : le frontend est
construit par Vite, servi par Nginx et proxyfie `/api` et `/health` vers `api:8000`.
L'interface est disponible sur `http://127.0.0.1:8080`. Le port web est publié uniquement
sur la boucle locale ; l'architecture est same-origin, sans CORS.

Dans le conteneur, Uvicorn écoute sur `0.0.0.0` ; côté hôte, le port est publié uniquement sur `127.0.0.1` pour éviter d'exposer l'API sans authentification sur le réseau.

Vérifications dans le conteneur :

```powershell
docker run --rm architecture-guardian:local architecture-guardian load workspace.dsl
docker run --rm architecture-guardian:local architecture-guardian evaluate workspace.dsl --format json
docker run --rm architecture-guardian:local architecture-guardian analyze workspace.dsl --no-ai
docker run --rm architecture-guardian:local python scripts/analyze_architecture.py workspace.dsl --mock
docker run --rm -i architecture-guardian:local python -m architecture_guardian.interfaces.mcp
```

Le serveur REST et la CLI ont été testés dans les conteneurs M6 et M7 ; le serveur MCP
reste opérationnel avec un client stdio réel (`load_architecture`,
`evaluate_architecture`, `analyze_architecture`).

L'analyse IA reste désactivée par défaut dans l'image. Pour un appel live, passer `OPENCODE_API_KEY` à l'exécution, sans l'inscrire dans l'image ni dans `docker-compose.yml`.

### Tests et qualité

```powershell
uv run pytest -m "not integration"
uv run pytest -m integration
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
```

Les tests d'intégration utilisent le vrai WAR et Java. Le test symlink est ignoré sous Windows lorsque le privilège de création de lien symbolique n'est pas accordé ; il passe dans le conteneur Linux. Résultat vérifié le 03/12/2026 : backend `258 passed, 2 skipped` (live AI et symlink), frontend `54 fichiers, 244 tests` réussis.

Le test live OpenCode Go est explicitement opt-in :

```powershell
$env:GUARDIAN_AI_LIVE_TESTS = "true"
$env:OPENCODE_API_KEY = "<clé non commitée>"
uv run pytest -m live_ai
```

Sans ces variables, il est ignoré. Aucun test unitaire n'appelle le réseau.

### Commandes et vérifications (M4–M7)

| Commande | Milestone | Statut |
|---|---|---|
| `uv run python scripts/analyze_architecture.py ... --mock` | M4 | **Testé** |
| `uv run pytest -m live_ai` | M4 | **Non exécuté** (clé absente) |
| `uv run python -m architecture_guardian.interfaces.mcp` | M5 | **Testé** (stdio, client MCP) |
| `uv run pytest tests/unit/mcp` | M5 | **Testé** |
| `uv run pytest tests/integration/mcp` | M5 | **Testé** (WAR réel) |
| `uv run architecture-guardian load workspace.dsl` | M6 | **Testé** |
| `uv run architecture-guardian evaluate workspace.dsl --format json` | M6 | **Testé** |
| `uv run architecture-guardian analyze workspace.dsl --no-ai` | M6 | **Testé** |
| `uv run pytest tests/unit/rest tests/unit/cli tests/unit/reporting` | M6 | **Testé** |
| `uv run pytest tests/integration/rest tests/integration/cli` | M6 | **Testé** (WAR réel) |
| `docker build -t architecture-guardian:m6 .` | M6 | **Testé** |
| `docker run --rm -p 127.0.0.1:8000:8000 architecture-guardian:m6` | M6 | **Testé** |
| `docker run --rm architecture-guardian:m6 architecture-guardian evaluate workspace.dsl --format json` | M6 | **Testé** |
| `cd frontend && npm run typecheck` | M7 | **Testé** |
| `cd frontend && npm run lint` | M7 | **Testé** |
| `cd frontend && npm run format:check` | M7 | **Testé** |
| `cd frontend && npm test` | M7 | **Testé** (54 fichiers, 244 tests) |
| `cd frontend && npm run build` | M7 | **Testé** |
| `docker build -t architecture-guardian-web:local frontend` | M7 | **Testé** |
| `docker build -t architecture-guardian:m7-backend .` | M7 | **Testé** |
| Intégration Nginx + API (Docker) | M7 | **Testée** (health, SPA, load 1.1, M3 PASS, M4 mock, 404 problem+json) |
| Interface Web Vue.js 3 + TypeScript | M7 | **Validée techniquement** ; validation utilisateur en attente |
| GitHub Actions CI/CD | M8 | Lot 0/1 livrés ; validation GitHub en attente |
| Terraform / AWS | M9 | À venir |

---

## 8. Roadmap

| Milestone | Objet |
|---|---|
| **M0** | Cadrage, architecture, ADR, spécifications, roadmap et `CLAUDE.md` |
| **M1** | Socle technique Python, configuration, logging, health — terminé et validé |
| **M2** | Intégration Structurizr, validation DSL, export JSON, modèle C4 interne, image Docker — terminé et validé |
| **M3** | Moteur de règles YAML et catalogue initial — terminé et validé |
| **M4** | Analyse IA optionnelle OpenCode Go/DeepSeek, mode mock, grounding — terminé et validé |
| **M5** | Serveur MCP stdio (load/evaluate/analyze) — terminé et validé ; comparaison différée |
| **M6** | API REST, CLI et reporting JSON/Markdown — terminé et validé |
| **M7** | Interface Web Vue.js 3 + TypeScript — réalisée et validée techniquement ; validation utilisateur en attente |
| **M8** | GitHub Actions CI/CD, artifacts et quality gates — Lots 0/1 livrés |
| **M9** | Terraform et infrastructure AWS — planifié |

Chaque milestone est validé avant de passer au suivant. Voir [docs/roadmap.md](docs/roadmap.md).

La comparaison d'architectures, l'authentification, la persistance et l'historique restent
hors périmètre à ce stade.

---

## 9. Méthode de travail

- Travail par milestones indépendants.
- Approche TDD : comportement attendu, tests, implémentation, refactorisation.
- Aucune dépendance externe obligatoire pour les tests unitaires.
- L'IA est mockée dans les tests.
- Chaque milestone se termine par un compte rendu, les tests exécutés et une proposition de message de commit.
- Aucun milestone suivant n'est anticipé sans demande explicite.

---

## 10. Sécurité

- Les secrets sont lus depuis l'environnement, jamais commités.
- Les clés API ne doivent jamais apparaître dans les logs, rapports ou artifacts.
- Les références de fichiers sont limitées à des racines autorisées ; pas de chemin absolu ni de traversée `..`.
- Les commandes externes sont exécutées sans shell, avec timeout.
- Les contenus d'architecture sont traités comme des **données non fiables**.
- L'analyse IA est désactivée par défaut et nécessite une activation explicite.
- Les propriétés sensibles sont expurgées avant tout appel à un service externe.
- Le contexte d'architecture est traité comme non fiable ; le prompt système interdit de suivre les instructions qu'il contient.
- Aucun outil n'est exposé au modèle ; un seul appel sans état par analyse, sans retry.
- Les références IA sont vérifiées contre le modèle C4 et le rapport M3 ; `grounded` est calculé par l'application.
- REST n'accepte aucun upload ni DSL inline ; seuls des chemins logiques allowlistés sont acceptés.
- La taille du corps REST est limitée par `GUARDIAN_MAX_REQUEST_BODY_BYTES`.
- En local, l'API écoute sur `127.0.0.1` ; le port Docker est publié sur `127.0.0.1` côté hôte.
- Le rapport Markdown échappe les contenus non fiables ; aucun HTML brut n'est généré.
- Aucun chemin absolu, prompt IA ou réponse brute n'est inclus dans les rapports.

---

## 11. Limitations connues

- Le test live OpenCode Go n'a pas été exécuté faute de clé `OPENCODE_API_KEY` ; le mode mock reste la référence reproductible.
- Le chemin `chat/completions`, le comportement réel de `response_format` et les erreurs `429` ne sont pas encore vérifiés en live.
- L'URL de base OpenCode Go fournie diffère de celle publiée dans les métadonnées du modèle ; elle reste configurable.
- Le serveur MCP est limité au transport `stdio` ; aucun transport HTTP/SSE n'est exposé.
- L'annotation `openWorldHint=False` reflète la configuration par défaut (IA désactivée). Si l'IA live est activée, `analyze_architecture` effectue un appel externe ; l'annotation devra être réévaluée (décision en attente).
- Aucune persistance de rapport n'existe dans le MVP, donc `get_analysis_report` n'est pas exposé.
- La comparaison d'architectures, `/compare` et `compare_architectures` sont différées.
- L'API REST M6 ne propose pas `/rules` ni d'authentification ; elle est destinée à un usage local.
- Le format lisible est Markdown ; le HTML dérivé prévu par ADR-009 est différé et ADR-009 est amendé par ADR-012.
- L'analyse IA est consultative et non exhaustive ; elle ne remplace jamais M3 ni une revue humaine.
- Aucun historique d'analyse n'est conservé, ni côté backend ni côté frontend : un rechargement de page réinitialise la session.
- Le workflow GitHub Actions a ses Lots 0/1 livrés ; son exécution réelle sur GitHub reste à confirmer.
- L'interface Web M7 est réalisée et validée techniquement, mais sa **validation utilisateur finale est en attente** ; Terraform/AWS reste planifié au M9.
- L'interface web n'a ni authentification, ni comptes, ni rôles. Elle est destinée à un usage local ou à un réseau maîtrisé.
- Les contrôles axe-core sont automatisés et ciblés ; un audit RGAA manuel (contrastes, zoom/reflow, lecteur d'écran) reste à effectuer.
- Le provider IA mock est la référence reproductible ; le provider OpenCode Go réel n'a pas été validé en live.
- Le test de protection symlink est ignoré sous Windows sans privilège de création de lien symbolique ; il est exécuté dans le conteneur Linux.
- Le WAR Structurizr et le JRE embarqués dans l'image Docker restent soumis à leurs
  propres conditions d'utilisation ; ils ne sont pas couverts par la licence du dépôt.

---

## 12. Licence

Architecture Guardian est distribué sous **Apache License 2.0**.

- Texte complet : [LICENSE](LICENSE)
- Référence officielle : <https://www.apache.org/licenses/LICENSE-2.0>

### Droits accordés

La licence autorise :

- l'utilisation personnelle et professionnelle ;
- l'utilisation commerciale, y compris l'intégration dans des produits propriétaires et
  des offres SaaS ;
- la modification du code ;
- la redistribution en source ou sous forme compilée ;
- le bénéfice de la concession de brevets prévue par Apache 2.0.

### Obligations

Toute redistribution ou modification doit respecter les conditions de la licence,
notamment :

- fournir une copie de la licence Apache 2.0 aux destinataires ;
- conserver les mentions de copyright, de brevets, de marques et d'attribution ;
- signaler de manière visible les fichiers modifiés ;
- inclure les éventuels textes `NOTICE` applicables ;
- ne pas utiliser les marques ou noms du projet pour suggérer une approbation.

### Absence de garantie

Le logiciel est fourni **« AS IS »**, sans garantie expresse ou implicite, y compris sans
garantie de qualité marchande, d'adéquation à un usage particulier ou d'absence de
contrefaçon. Les auteurs et contributeurs ne sont pas responsables des dommages liés à
son utilisation, conformément aux sections 7 et 8 de la licence.

### Portée et transparence

Apache 2.0 est une licence **permissive**. Elle n'empêche pas des tiers, y compris des
concurrents, de modifier, distribuer ou commercialiser une version dérivée du projet.
Architecture Guardian ne revendique aucune exclusivité ni protection contre ce type
d'usage ; la licence organise les droits et obligations, pas une barrière commerciale.

### Titulaire et dépendances tierces

- **Copyright :** © 2026 Mustapha SAKKA, auteur des commits du dépôt.
  **Point à confirmer avant publication :** la titularité exacte (personne physique,
  employeur ou entité juridique) doit être validée ; aucune autre entité n'est affirmée.
- **NOTICE :** aucun fichier `NOTICE` n'est ajouté. Aucun texte `NOTICE` tiers n'a été
  identifié dans le dépôt ou dans le WAR Structurizr examiné. Les dépendances conservent
  leurs propres licences (MIT, BSD, ISC, Apache-2.0) ; `axe-core` (MPL-2.0) est une
  dépendance de développement et n'est pas distribuée dans le bundle de production.
- **Image Docker :** le WAR Structurizr et le JRE OpenJDK 21 embarqués dans l'image
  applicative ne sont pas couverts par la licence de ce dépôt. Leurs propres conditions
  d'utilisation s'appliquent à ces composants.
