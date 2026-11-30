# ADR-007 — Python 3.13, uv et image Docker reproductible

- **Statut :** Accepté — installation Python/uv validée au M1 ; image Docker construite et testée au M2
- **Date :** 2026-11-29
- **Portée :** outillage, dépendances, conteneurisation
- **Décideurs :** équipe Architecture Guardian

---

## Contexte

Le projet doit disposer d'un environnement :

- moderne et supporté ;
- reproductible localement et en CI ;
- compatible avec FastAPI, Pydantic, Anthropic et MCP ;
- capable d'exécuter Structurizr (Java 21+) ;
- simple à installer sur Windows et Linux.

Le poste local ne dispose que de Python 3.10.1, insuffisant pour FastAPI 0.165 (≥ 3.11) et pour la cible 3.12+.

## Décision

- **Python 3.13**.
- **uv** pour l'installation de Python, la gestion de l'environnement et des dépendances.
- `pyproject.toml` + `uv.lock` commités.
- Ruff pour le lint et le format.
- MyPy en mode strict pour le typage.
- pytest pour les tests.
- Image Docker basée sur `python:3.13-slim`, avec JRE OpenJDK 21 et war Structurizr épinglé — construite et testée au M2.
- Utilisateur non-root dans l'image.
- `.env.example` sans secret.

### Versions vérifiées le 29/11/2026

| Bibliothèque | Version | `requires_python` |
|---|---|---|
| FastAPI | 0.165.0 | ≥ 3.11 |
| Pydantic | 2.14.4 | ≥ 3.10 |
| pydantic-settings | 2.16.3 | ≥ 3.11 |
| Uvicorn | 0.55.0 | ≥ 3.11 |
| anthropic | 2.14.0 | ≥ 3.10 |
| mcp | 2.3.0 | ≥ 3.10 |
| pytest | 9.2.0 | ≥ 3.10 |
| pytest-asyncio | 1.5.0 | ≥ 3.10 |
| Ruff | 0.17.6 | ≥ 3.7 |
| MyPy | 2.4.1 | ≥ 3.10 |
| Jinja2 | 3.1.6 | ≥ 3.7 |
| PyYAML | 6.0.4 | ≥ 3.10 |
| httpx2 | 2.16.2 | ≥ 3.11 |

Les métadonnées PyPI de ces versions ont été vérifiées au M0. Les dépendances du socle M1/M2/M3 (FastAPI, Pydantic, pydantic-settings, Uvicorn, pytest, Ruff, MyPy, httpx2, PyYAML) ont été installées et testées. Anthropic, MCP et Jinja2 restent à installer aux milestones concernés. `httpx2` remplace `httpx` pour le `TestClient` de Starlette 1.10, qui déprécie l'ancien client HTTP.

### Vérifications Docker aux M2/M3

- Image construite avec `python:3.13-slim`, OpenJDK 21, le WAR vérifié et les règles YAML.
- Exécution non-root : `uid=10001(guardian)`.
- Healthcheck Docker : `healthy`.
- Chargement réel dans le conteneur : 22 éléments, 20 relations, 4 vues.
- Évaluation réelle dans le conteneur : 7 règles actives, gate PASS sur le workspace complet.
- DSL invalide dans le conteneur : code `DSL_VALIDATION_FAILED`.
- Suite complète dans le conteneur : `116 passed` après M3.
- Taille observée : environ 988 Mo.

## Alternatives étudiées

| Alternative | Raison du rejet |
|---|---|
| Python 3.12 | Valide, mais 3.13 est disponible et supporté |
| Python système 3.10 | Incompatible avec FastAPI 0.165 et la cible |
| pip + requirements.txt | Moins reproductible, pas de gestion de Python |
| Poetry | Fonctionnel, mais uv est plus simple et plus rapide |
| Conda | Sur-dimensionné pour ce projet |
| Image Docker sans JRE | Impossible d'exécuter Structurizr |
| JRE 27 dans l'image | La compatibilité Structurizr doit être prouvée ; 21 est la version documentée |

## Conséquences positives

- Environnement reproductible.
- Installation simple sur Windows.
- Versions verrouillées.
- Image Docker autonome avec Python, Java et Structurizr.
- Bonne base pour la CI.

## Conséquences négatives

- Installation initiale de `uv` et Python 3.13.
- Image Docker plus lourde à cause du JRE et du war.
- Nécessité de maintenir `uv.lock`.
- Java 27 local est validé ; Java 21 est utilisé dans l'image Docker.
- Image volumineuse (~987 Mo) à cause du JRE et du WAR.

## Points de vigilance

- Ne pas installer de dépendance hors `pyproject.toml`.
- Ne pas committer `.venv/`, `.env` ou des secrets.
- Épingler la version du war et vérifier son empreinte.
- Mettre à jour ce document si une version majeure change.
- L'image est construite et testée au M2 ; Docker Desktop doit être démarré pour la reconstruire.
- Le WAR doit rester lisible par l'utilisateur non-root (permissions `0644`).
- Vérifier que l'image démarre sans privilèges.

## Références

- [README](../../README.md)
- [Spécification MVP](../specifications/mvp.md)
