# Architecture Guardian

**Architecture as Code & AI — POC de gouvernance architecturale**

Architecture Guardian analyse un modèle d'architecture C4 décrit en Structurizr DSL, exécute des règles de conformité déterministes, produit un rapport exploitable et propose une analyse qualitative optionnelle via OpenCode Go et DeepSeek V4.1 Flash.

> **Statut :** Milestone 5 — serveur MCP stdio réalisé et testé. M6 non démarré.
> Le socle charge un workspace DSL, le mappe vers le modèle C4 interne, évalue un catalogue YAML de règles, calcule un quality gate et produit une analyse qualitative séparée. M2, M3 et M4 sont exposés via MCP sans duplication de logique métier. Le test live OpenCode Go n'a pas été exécuté faute de clé `OPENCODE_API_KEY` ; le mode mock est la référence reproductible.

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
- **Une seule logique métier** : REST, MCP et CLI appellent les mêmes cas d'utilisation.
- **Traçabilité** : chaque violation, recommandation et analyse doit pouvoir être reliée au modèle, à une règle ou à une source identifiée.
- **Sécurité par conception** : pas d'accès arbitraire aux fichiers, pas de shell, pas de secret dans les logs ou les rapports.
- **Pas de complexité prématurée** : pas de framework d'agents, pas de base de données, pas d'abstraction sans besoin démontré.

---

## 3. Périmètre du MVP

| # | Fonctionnalité | Description |
|---|---|---|
| 1 | Chargement Structurizr | Validation du DSL et export JSON via l'outil officiel Structurizr |
| 2 | Modèle C4 interne | Conversion du JSON Structurizr en modèle indépendant de l'outil |
| 3 | Moteur de règles | Règles YAML, exécution déterministe, statuts et sévérités |
| 4 | Rapport JSON | Rapport canonique, versionné et exploitable par la CI |
| 5 | Analyse IA optionnelle | Appel OpenCode Go structuré, JSON validé par Pydantic, avec modes mock et désactivé |
| 6 | Serveur MCP | Outils lecture/analyse réutilisant les cas d'utilisation |
| 7 | API REST et CLI | Exposition des mêmes cas d'utilisation, sans logique métier dupliquée |
| 8 | GitLab CI/CD | Lint, tests, validation, rapport et quality gates |

### Hors périmètre du MVP

- **Architecture Drift** : comparaison entre l'architecture déclarée et l'implémentation réelle (code, configuration, infrastructure).
- **Agent IA autonome** utilisant des outils MCP.
- **Persistance en base de données**.
- Détection sémantique complexe des changements entre deux modèles.

Ces évolutions sont documentées dans la roadmap et ne doivent pas être anticipées par des choix de conception bloquants.

---

## 4. Architecture en un coup d'œil

```text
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

### Socle M5

```text
src/architecture_guardian/
├── domain/
│   ├── diagnostics.py         # diagnostics M2
│   ├── model/                 # modèle C4 interne, sans dépendance Structurizr
│   ├── rules/                 # règles, résultats, moteur, quality gate
│   └── analysis/              # rapport qualitatif, risques, preuves, statuts M4
├── application/
│   ├── dto.py
│   ├── ports/                 # ArchitectureLoader, RuleCatalogLoader, ArchitectureAnalysisProvider
│   ├── services/              # QualityGateEvaluator, contexte sûr, grounding
│   └── use_cases/             # LoadArchitecture, EvaluateArchitecture, AnalyzeArchitecture
├── infrastructure/
│   ├── config/settings.py
│   ├── logging/
│   ├── structurizr/           # WAR, subprocess, JSON mapper, intégrité
│   ├── rules/                 # YAML, Pydantic, registre, évaluateurs
│   └── ai/                    # OpenCode Go, mock, désactivé, schémas, prompts
├── interfaces/
│   ├── rest/                  # FastAPI health
│   ├── mcp/                   # serveur MCP stdio, schémas, handlers
│   └── cli/                   # placeholder
├── bootstrap/                 # composition root (REST, MCP)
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

### Interfaces

REST, MCP et CLI exposent les mêmes cas d'utilisation, sans duplication de logique métier. Le serveur MCP est opérationnel au M5 ; REST reste limité au health check et la CLI est prévue au M6.

| Interface | Contrats |
|---|---|
| REST M1 | `GET /health` (canonique), `GET /api/v1/health` (alias M0) |
| REST M6 (cible) | `POST /api/v1/architectures/validate`, `POST /api/v1/architectures/analyze`, `POST /api/v1/architectures/compare`, `GET /api/v1/architectures/rules` |
| MCP M5 | `load_architecture`, `evaluate_architecture`, `analyze_architecture` (stdio) |
| CLI M6 (cible) | `validate`, `analyze`, `compare`, `report`, `rules` |

Les outils MCP livrés au M5 réutilisent `LoadArchitecture`, `EvaluateArchitecture` et `AnalyzeArchitecture`. `get_analysis_report` n'est pas exposé faute de persistance ; `compare_architectures` reste une évolution ultérieure.

---

## 5. Stack technique et statut des décisions

Versions vérifiées sur PyPI et la documentation officielle le **29/11/2026**. Les métadonnées OpenCode Go ont été vérifiées le **30/11/2026**. Les installations et les tests hors réseau M1/M2/M3/M4/M5 ont été exécutés.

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
| Architecture as Code | Structurizr 2026.09.19 — WAR SHA-256 `AC1A2806…90F1` | **Validé** (validate, export et mapping testés M2) |
| Runtime Structurizr | Java 27 local, Java 21 dans Docker | **Validé** (M2) |
| Mapping JSON | JSON Structurizr → modèle C4 interne | **Validé** (M2) |
| Règles YAML | PyYAML 6.0.4 + validation Pydantic | **Validé** (M3) |
| Moteur de règles | 8 règles, 5 statuts, relations explicites/implicites | **Validé** (M3) |
| Quality gate | CRITICAL/HIGH bloquants, INCONCLUSIVE advisory | **Validé** (M3) |
| Tests | pytest 9.2.0, pytest-asyncio 1.5.0, marqueur `live_ai` | **Validé** (M1/M2/M3/M4/M5 hors live) |
| Client de test | httpx2 2.16.2 | **Validé** |
| Qualité | Ruff 0.17.6, MyPy 2.4.1 | **Validé** (M1/M2/M3/M4/M5) |
| Conteneurisation | Docker — Python 3.13 + JRE 21 + WAR + règles + IA mock + MCP | **Validé** (M2/M3/M4/M5) |
| CI/CD | GitLab CI | **En attente** (runner/registry ; ne bloque pas M1-M6) |
| Comparaison | Diff déterministe + `/compare` REST/MCP/CLI | **Différé** ; non implémenté |

---

## 6. Documentation

| Document | Contenu |
|---|---|
| [CLAUDE.md](CLAUDE.md) | Instructions permanentes pour Claude Code |
| [docs/architecture/architecture.md](docs/architecture/architecture.md) | Architecture cible, diagrammes C4, flux et extensions |
| [docs/specifications/mvp.md](docs/specifications/mvp.md) | Périmètre fonctionnel et technique du MVP |
| [docs/rules.md](docs/rules.md) | Format YAML, catalogue, statuts, quality gate et extension |
| [docs/ai-analysis.md](docs/ai-analysis.md) | Analyse IA optionnelle, OpenCode Go, contexte sûr, grounding et limites |
| [docs/mcp.md](docs/mcp.md) | Serveur MCP stdio, outils, configuration Claude Code, sécurité et limites |
| [docs/roadmap.md](docs/roadmap.md) | Roadmap M0 à M7 et évolutions hors MVP |
| [docs/decisions/](docs/decisions/) | Architecture Decision Records |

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

### Lancement local

```powershell
uv run uvicorn architecture_guardian.main:app --reload --host 127.0.0.1 --port 8000
```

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
docker build -t architecture-guardian:m5 .
docker run --rm -p 8000:8000 architecture-guardian:m5
docker compose up --build
```

L'image contient Python 3.13, Java 21, le WAR vérifié, les règles YAML, l'application et le serveur MCP. Elle s'exécute avec l'utilisateur non-root `guardian`, expose `GET /health` et possède un healthcheck Docker. Taille observée au M5 : environ 1,1 Go (dépendances MCP incluses). Le health check et les démonstrations M4/M5 ont été exécutés dans le conteneur.

Vérifications dans le conteneur :

```powershell
docker run --rm architecture-guardian:m5 python scripts/smoke_load.py workspace.dsl
docker run --rm architecture-guardian:m5 python scripts/evaluate_architecture.py workspace.dsl
docker run --rm architecture-guardian:m5 python scripts/analyze_architecture.py workspace.dsl --mock
docker run --rm architecture-guardian:m5 python scripts/analyze_architecture.py examples/interventions-non-compliant.dsl --mock
docker run --rm -i architecture-guardian:m5 python -m architecture_guardian.interfaces.mcp
```

Le serveur MCP Docker a été testé avec un client stdio réel : `load_architecture` (22 éléments, 20 relations), `evaluate_architecture` (gate PASS, 7 règles) et `analyze_architecture` avec `enable_ai=false` (`SKIPPED` / `AI_DISABLED`, gate PASS).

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

Les tests d'intégration utilisent le vrai WAR et Java. Le test symlink est ignoré sous Windows lorsque le privilège de création de lien symbolique n'est pas accordé ; il passe dans le conteneur Linux. Résultat local M5 : `205 passed, 2 skipped` (live AI et symlink).

Le test live OpenCode Go est explicitement opt-in :

```powershell
$env:GUARDIAN_AI_LIVE_TESTS = "true"
$env:OPENCODE_API_KEY = "<clé non commitée>"
uv run pytest -m live_ai
```

Sans ces variables, il est ignoré. Aucun test unitaire n'appelle le réseau.

### Commandes à venir

| Commande | Milestone | Statut |
|---|---|---|
| `uv run python scripts/analyze_architecture.py ... --mock` | M4 | **Testé** |
| `uv run pytest -m live_ai` | M4 | **Non exécuté** (clé absente) |
| `uv run python -m architecture_guardian.interfaces.mcp` | M5 | **Testé** (stdio, client MCP) |
| `uv run pytest tests/unit/mcp` | M5 | **Testé** |
| `uv run pytest tests/integration/mcp` | M5 | **Testé** (WAR réel) |
| `docker build -t architecture-guardian:m5 .` | M5 | **Testé** |
| `docker run --rm -i architecture-guardian:m5 python -m architecture_guardian.interfaces.mcp` | M5 | **Testé** (client stdio) |
| CLI `guardian` | M6 | À définir |

---

## 8. Roadmap

| Milestone | Objet |
|---|---|
| **M0** | Cadrage, architecture, ADR, spécifications, roadmap et `CLAUDE.md` |
| **M1** | Socle technique Python, configuration, logging, health — terminé et validé |
| **M2** | Intégration Structurizr, validation DSL, export JSON, modèle C4 interne, image Docker — terminé et validé |
| **M3** | Moteur de règles YAML et catalogue initial — terminé et validé |
| **M4** | Analyse IA optionnelle OpenCode Go/DeepSeek, mode mock, grounding — terminé et validé |
| **M5** | Serveur MCP stdio (load/evaluate/analyze) — réalisé et testé ; comparaison différée |
| **M6** | API REST, CLI et reporting JSON/HTML |
| **M7** | GitLab CI/CD, artifacts et quality gates |

Chaque milestone est validé avant de passer au suivant. Voir [docs/roadmap.md](docs/roadmap.md).

La roadmap du projet définit M6 (API REST, CLI et reporting) et M7 (GitLab CI/CD). Aucun jalon M8/M9 n'est défini à ce stade ; toute extension sera ajoutée à la roadmap avant implémentation.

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

---

## 11. Limitations connues

- Le test live OpenCode Go n'a pas été exécuté faute de clé `OPENCODE_API_KEY` ; le mode mock reste la référence reproductible.
- Le chemin `chat/completions`, le comportement réel de `response_format` et les erreurs `429` ne sont pas encore vérifiés en live.
- L'URL de base OpenCode Go fournie diffère de celle publiée dans les métadonnées du modèle ; elle reste configurable.
- Le serveur MCP est limité au transport `stdio` ; aucun transport HTTP/SSE n'est exposé.
- L'annotation `openWorldHint=False` reflète la configuration par défaut (IA désactivée). Si l'IA live est activée, `analyze_architecture` effectue un appel externe ; l'annotation devra être réévaluée (décision en attente).
- Aucune persistance de rapport n'existe dans le MVP, donc `get_analysis_report` n'est pas exposé.
- La comparaison d'architectures et `compare_architectures` sont différées.
- L'API REST se limite au health check ; la CLI n'est pas encore implémentée.
- L'analyse IA est consultative et non exhaustive ; elle ne remplace jamais M3 ni une revue humaine.
- Aucun historique d'analyse n'est conservé.
- La pipeline GitLab CI/CD reste à mettre en place au M7 ; aucun runner n'est encore confirmé.
- Le test de protection symlink est ignoré sous Windows sans privilège de création de lien symbolique ; il est exécuté dans le conteneur Linux.
- La politique de licence reste à définir.

---

## 12. Licence

À définir. Aucune licence n'est appliquée à ce stade.
