# Architecture Guardian

**Architecture as Code & AI — POC de gouvernance architecturale**

Architecture Guardian analyse un modèle d'architecture C4 décrit en Structurizr DSL, exécute des règles de conformité déterministes, produit un rapport exploitable et propose une analyse qualitative optionnelle assistée par Claude.

> **Statut :** Milestone 0 — cadrage et documentation. Le Milestone 1 n'est pas démarré.
> Aucune fonctionnalité métier ni commande applicative n'est encore opérationnelle.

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

### Interfaces prévues

REST, MCP et CLI exposent les mêmes cas d'utilisation, sans duplication de logique métier.

| Interface | Contrats |
|---|---|
| REST | `POST /api/v1/architectures/validate`, `POST /api/v1/architectures/analyze`, `POST /api/v1/architectures/compare`, `GET /api/v1/architectures/rules`, `GET /api/v1/health` |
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
| API | FastAPI 0.165.0 | **Validé sous réserve** (installation M1) |
| Validation | Pydantic 2.14.4 | **Validé sous réserve** (installation M1) |
| Configuration | pydantic-settings 2.16.3 | **Validé sous réserve** (installation M1) |
| IA | SDK Anthropic 2.14.0, modèle configurable | **À vérifier** (M4) ; modèle et effort choisis au M4 |
| MCP | SDK `mcp` 2.3.0, `MCPServer` | **À vérifier** (API v2, tests M5) |
| Architecture as Code | Structurizr 2026.09.19 (`validate`, `export -format json`) | **Orientation validée ; compatibilité d'exécution à vérifier** (M2) |
| Runtime Structurizr | Java 21+ ; Java 27 local à tester | **À vérifier** (M2) |
| Tests | pytest 9.2.0, pytest-asyncio 1.5.0 | **Validé sous réserve** (installation M1) |
| Qualité | Ruff 0.17.6, MyPy 2.4.1 | **Validé sous réserve** (installation M1) |
| Conteneurisation | Docker | **À vérifier** (daemon à démarrer) |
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

### Prérequis cibles

- Python 3.13
- `uv`
- Java 21+ pour Structurizr
- Docker (optionnel pour le développement local, requis pour l'image et la CI)
- Une clé `ANTHROPIC_API_KEY` uniquement pour l'analyse IA réelle
- Un runner GitLab uniquement à partir du M7 ; il n'est pas requis pour M1-M6

Aucun appel IA réel n'est nécessaire pour développer ou tester les milestones M1 à M3. Le mode mock est la référence jusqu'au M4.

### Commandes

**Aucune commande applicative n'est encore opérationnelle à l'issue du Milestone 0.**
Les commandes seront ajoutées et vérifiées au fur et à mesure des milestones :

| Commande | Milestone | Statut |
|---|---|---|
| `uv sync` | M1 | À définir |
| `uv run pytest` | M1 | À définir |
| `uv run ruff check .` | M1 | À définir |
| `uv run mypy src` | M1 | À définir |
| Lancement de l'API | M6 | À définir |
| Lancement du serveur MCP | M5 | À définir |
| CLI `guardian` | M6 | À définir |

Aucune commande ne doit être documentée comme opérationnelle avant d'avoir été réellement exécutée.

---

## 8. Roadmap

| Milestone | Objet |
|---|---|
| **M0** | Cadrage, architecture, ADR, spécifications, roadmap et `CLAUDE.md` |
| **M1** | Socle technique Python, configuration, logging, health, Docker |
| **M2** | Intégration Structurizr, validation DSL, export JSON, modèle C4 interne |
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
