# Architecture Guardian

**Architecture as Code & AI — POC de gouvernance architecturale**

Architecture Guardian analyse un modèle d'architecture C4 décrit en Structurizr DSL, exécute des règles de conformité déterministes, produit un rapport exploitable et propose une analyse qualitative optionnelle assistée par Claude.

> **Statut :** Milestone 3 — moteur de règles déterministe implémenté, en attente de validation.
> Le socle charge un workspace DSL, le mappe vers le modèle C4 interne, évalue un catalogue YAML de règles et calcule un quality gate. L'analyse IA arrive au M4.

---

## 1. Vision

Un architecte doit pouvoir répondre rapidement à trois questions :

1. Le modèle d'architecture est-il valide et conforme aux standards de l'organisation ?
2. Quels sont les risques structurels, les dépendances interdites ou les informations manquantes ?
3. Que recommander pour améliorer l'architecture, sans automatiser la décision architecturale ?

Architecture Guardian répond à ces questions avec deux moteurs complémentaires :

- un **moteur de règles déterministe**, reproductible et auditable ;
- une **analyse IA consultative**, activée explicitement, qui explique et recommande sans jamais remplacer les contrôles déterministes.

Le modèle d'architecture versionné dans Git est la **source de vérité**. L'IA ne doit jamais inventer de composants, de relations ou de propriétés absents du modèle.

---

## 2. Principes non négociables

- **Déterministe d'abord** : les contrôles de conformité sont exécutés par un moteur de règles classique.
- **IA consultative** : l'IA ne bloque jamais une pipeline et ne prend jamais de décision architecturale.
- **Architecture hexagonale** : le domaine ne dépend d'aucun framework, ni de Structurizr, ni d'Anthropic, ni de MCP.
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
| 5 | Analyse IA optionnelle | Appel Anthropic structuré, validé par Pydantic, avec mode mock |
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
Infrastructure (Structurizr, YAML, Anthropic, reporting, config)
```

Règles de dépendance :

- Le **domaine** n'utilise que la bibliothèque standard Python.
- L'**application** dépend du domaine et définit les ports.
- L'**infrastructure** implémente les ports.
- Les **interfaces** appellent les cas d'utilisation, sans logique métier.
- Le **bootstrap** assemble les dépendances.

Voir [docs/architecture/architecture.md](docs/architecture/architecture.md) pour les diagrammes C4 et le détail des flux.

### Socle M3

```text
src/architecture_guardian/
├── domain/
│   ├── diagnostics.py         # diagnostics M2
│   ├── model/                 # modèle C4 interne, sans dépendance Structurizr
│   └── rules/                 # règles, résultats, moteur, quality gate
├── application/
│   ├── dto.py
│   ├── ports/                 # ArchitectureLoader, RuleCatalogLoader
│   ├── services/              # QualityGateEvaluator
│   └── use_cases/             # LoadArchitecture, EvaluateArchitecture
├── infrastructure/
│   ├── config/settings.py
│   ├── logging/
│   ├── structurizr/           # WAR, subprocess, JSON mapper, intégrité
│   └── rules/                 # YAML, Pydantic, registre, évaluateurs
├── interfaces/
│   ├── rest/                  # FastAPI health
│   └── cli/                   # placeholder
├── bootstrap/                 # composition root
└── main.py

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
└── evaluate_architecture.py   # démonstration M3
```

### Interfaces prévues

REST, MCP et CLI exposent les mêmes cas d'utilisation, sans duplication de logique métier.

| Interface | Contrats |
|---|---|
| REST | `POST /api/v1/architectures/validate`, `POST /api/v1/architectures/analyze`, `POST /api/v1/architectures/compare`, `GET /api/v1/architectures/rules`, `GET /health` (canonique M1), `GET /api/v1/health` (alias M0) |
| MCP | `get_architecture`, `validate_architecture`, `get_architecture_rules`, `analyze_architecture`, `compare_architectures` |
| CLI | `validate`, `analyze`, `compare`, `report`, `rules` |

L'endpoint REST `/compare`, l'outil MCP `compare_architectures` et la commande CLI `compare` réutilisent le même cas d'utilisation `CompareArchitectures`.

---

## 5. Stack technique et statut des décisions

Versions vérifiées sur PyPI et la documentation officielle le **29/11/2026**. Les installations M1/M2 et les tests réels ont été exécutés.

| Sujet | Choix cible | Statut |
|---|---|---|
| Langage | Python 3.13 | **Validé** |
| Gestion dépendances | `uv` + `uv.lock` | **Validé** |
| API | FastAPI 0.165.0 | **Validé** (installé et testé M1) |
| Validation | Pydantic 2.14.4 | **Validé** (installé et testé M1) |
| Configuration | pydantic-settings 2.16.3 | **Validé** (installé et testé M1) |
| IA | SDK Anthropic 2.14.0, modèle configurable | **À vérifier** (M4) ; modèle et effort choisis au M4 |
| MCP | SDK `mcp` 2.3.0, `MCPServer` | **À vérifier** (API v2, tests M5) |
| Architecture as Code | Structurizr 2026.09.19 — WAR SHA-256 `AC1A2806…90F1` | **Validé** (validate, export et mapping testés M2) |
| Runtime Structurizr | Java 27 local, Java 21 dans Docker | **Validé** (M2) |
| Mapping JSON | JSON Structurizr → modèle C4 interne | **Validé** (M2) |
| Règles YAML | PyYAML 6.0.4 + validation Pydantic | **Validé** (M3) |
| Moteur de règles | 8 règles, 5 statuts, relations explicites/implicites | **Validé** (M3) |
| Quality gate | CRITICAL/HIGH bloquants, INCONCLUSIVE advisory | **Validé** (M3) |
| Tests | pytest 9.2.0, pytest-asyncio 1.5.0 | **Validé** (M1/M2/M3) |
| Client de test | httpx2 2.16.2 | **Validé** |
| Qualité | Ruff 0.17.6, MyPy 2.4.1 | **Validé** (M1/M2/M3) |
| Conteneurisation | Docker — Python 3.13 + JRE 21 + WAR + règles | **Validé** (M2/M3) |
| CI/CD | GitLab CI | **En attente** (runner/registry ; ne bloque pas M1-M6) |
| Comparaison | Diff déterministe + `/compare` REST/MCP/CLI | **Validé** |

---

## 6. Documentation

| Document | Contenu |
|---|---|
| [CLAUDE.md](CLAUDE.md) | Instructions permanentes pour Claude Code |
| [docs/architecture/architecture.md](docs/architecture/architecture.md) | Architecture cible, diagrammes C4, flux et extensions |
| [docs/specifications/mvp.md](docs/specifications/mvp.md) | Périmètre fonctionnel et technique du MVP |
| [docs/rules.md](docs/rules.md) | Format YAML, catalogue, statuts, quality gate et extension |
| [docs/roadmap.md](docs/roadmap.md) | Roadmap M0 à M7 et évolutions hors MVP |
| [docs/decisions/](docs/decisions/) | Architecture Decision Records |

---

## 7. Démarrage

### Prérequis

- Python 3.13 — `uv` peut l'installer.
- `uv` 0.13.10 ou supérieur.
- Java 21+ pour Structurizr — Java 27 testé localement, Java 21 dans Docker.
- Docker pour construire et tester l'image applicative.
- Aucune clé API requise pour M3.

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
docker build -t architecture-guardian:m3 .
docker run --rm -p 8000:8000 architecture-guardian:m3
docker compose up --build
```

L'image contient Python 3.13, Java 21, le WAR vérifié, les règles YAML et l'application. Elle s'exécute avec l'utilisateur non-root `guardian`, expose `GET /health` et possède un healthcheck Docker. Taille observée : environ 988 Mo.

Vérifications dans le conteneur :

```powershell
docker run --rm architecture-guardian:m3 python scripts/smoke_load.py workspace.dsl
docker run --rm architecture-guardian:m3 python scripts/evaluate_architecture.py workspace.dsl
docker run --rm architecture-guardian:m3 python scripts/evaluate_architecture.py examples/interventions-non-compliant.dsl
```

### Tests et qualité

```powershell
uv run pytest -m "not integration"
uv run pytest -m integration
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
```

Les tests d'intégration utilisent le vrai WAR et Java. Le test symlink est ignoré sous Windows lorsque le privilège de création de lien symbolique n'est pas accordé ; il passe dans le conteneur Linux. La suite complète passe dans Docker (`116 passed`).

### Commandes à venir

| Commande | Milestone | Statut |
|---|---|---|
| Analyse IA | M4 | À définir |
| Lancement du serveur MCP | M5 | À définir |
| CLI `guardian` | M6 | À définir |

---

## 8. Roadmap

| Milestone | Objet |
|---|---|
| **M0** | Cadrage, architecture, ADR, spécifications, roadmap et `CLAUDE.md` |
| **M1** | Socle technique Python, configuration, logging, health — terminé et validé |
| **M2** | Intégration Structurizr, validation DSL, export JSON, modèle C4 interne, image Docker — terminé et validé |
| **M3** | Moteur de règles YAML et catalogue initial — implémenté, en attente de validation |
| **M4** | Analyse IA optionnelle, modèle configurable, choix du modèle après benchmark |
| **M5** | Serveur MCP et comparaison déterministe |
| **M6** | API REST, CLI et reporting JSON/HTML |
| **M7** | GitLab CI/CD, artifacts et quality gates |

Chaque milestone est validé avant de passer au suivant. Voir [docs/roadmap.md](docs/roadmap.md).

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

---

## 11. Licence

À définir. Aucune licence n'est appliquée à ce stade.
