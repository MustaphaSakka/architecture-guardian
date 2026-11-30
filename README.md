# Architecture Guardian

**Architecture as Code & AI — POC de gouvernance architecturale**

Architecture Guardian analyse un modèle d'architecture C4 décrit en Structurizr DSL, exécute des règles de conformité déterministes, produit un rapport exploitable et propose une analyse qualitative optionnelle assistée par Claude.

> **Statut :** Milestone 1 — socle technique Python implémenté, en attente de validation.
> Le socle expose uniquement `GET /health` et son alias `GET /api/v1/health`. Les fonctionnalités métier arrivent à partir du M2.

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

### Socle M1

```text
src/architecture_guardian/
├── domain/                    # vide : concepts métier à venir
├── application/dto.py         # identité applicative partagée
├── infrastructure/
│   ├── config/settings.py     # configuration pydantic-settings
│   └── logging/               # logging stdlib + redaction
├── interfaces/
│   ├── rest/                  # FastAPI, routes, schémas, erreurs
│   └── cli/                   # placeholder, commandes prévues au M6
├── bootstrap/app.py           # composition root
└── main.py                    # point d'entrée ASGI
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

Versions vérifiées sur PyPI et la documentation officielle le **29/11/2026**. L'installation réelle et la compatibilité d'exécution seront confirmées aux milestones concernés.

| Sujet | Choix cible | Statut |
|---|---|---|
| Langage | Python 3.13 | **Validé** |
| Gestion dépendances | `uv` + `uv.lock` | **Validé** |
| API | FastAPI 0.165.0 | **Validé** (installé et testé M1) |
| Validation | Pydantic 2.14.4 | **Validé** (installé et testé M1) |
| Configuration | pydantic-settings 2.16.3 | **Validé** (installé et testé M1) |
| IA | SDK Anthropic 2.14.0, modèle configurable | **À vérifier** (M4) ; modèle et effort choisis au M4 |
| MCP | SDK `mcp` 2.3.0, `MCPServer` | **À vérifier** (API v2, tests M5) |
| Architecture as Code | Structurizr 2026.09.19 (`validate`, `export -format json`) | **Orientation validée ; compatibilité d'exécution à vérifier** (M2) |
| Runtime Structurizr | Java 21+ ; Java 27 local à tester | **À vérifier** (M2) |
| Tests | pytest 9.2.0, pytest-asyncio 1.5.0 | **Validé** (installé et testé M1) |
| Client de test | httpx2 2.16.2 | **Validé** (remplace httpx, déprécié par Starlette 1.10) |
| Qualité | Ruff 0.17.6, MyPy 2.4.1 | **Validé** (installé et testé M1) |
| Conteneurisation | Docker | **Reporté au M2** (hors critères M1 ; image Python + JRE + war) |
| CI/CD | GitLab CI | **En attente** (runner/registry ; ne bloque pas M1-M6) |
| Comparaison | Diff déterministe + `/compare` REST/MCP/CLI | **Validé** |

---

## 6. Documentation

| Document | Contenu |
|---|---|
| [CLAUDE.md](CLAUDE.md) | Instructions permanentes pour Claude Code |
| [docs/architecture/architecture.md](docs/architecture/architecture.md) | Architecture cible, diagrammes C4, flux et extensions |
| [docs/specifications/mvp.md](docs/specifications/mvp.md) | Périmètre fonctionnel et technique du MVP |
| [docs/roadmap.md](docs/roadmap.md) | Roadmap M0 à M7 et évolutions hors MVP |
| [docs/decisions/](docs/decisions/) | Architecture Decision Records |

---

## 7. Démarrage

### Prérequis

- Python 3.13 — `uv` peut l'installer.
- `uv` 0.13.10 ou supérieur.
- Java 21+ uniquement à partir du M2 (Structurizr).
- Docker non requis pour le M1 ; requis au M2 pour l'image applicative.
- Aucune clé API requise pour le M1.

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

### Tests et qualité

```powershell
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
```

Toutes ces commandes ont été exécutées avec succès pendant le M1.

### Commandes à venir

| Commande | Milestone | Statut |
|---|---|---|
| Lancement du serveur MCP | M5 | À définir |
| CLI `guardian` | M6 | À définir |
| Image Docker | M2 | Reportée du M1 |

---

## 8. Roadmap

| Milestone | Objet |
|---|---|
| **M0** | Cadrage, architecture, ADR, spécifications, roadmap et `CLAUDE.md` |
| **M1** | Socle technique Python, configuration, logging, health — implémenté, en attente de validation |
| **M2** | Intégration Structurizr, validation DSL, export JSON, modèle C4 interne, image Docker |
| **M3** | Moteur de règles YAML et catalogue initial |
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
