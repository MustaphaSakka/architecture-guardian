# Roadmap — Architecture Guardian

> **Statut au 04/12/2026 :** M0 à M6 terminés et validés. **M7 réalisé et validé
> techniquement ; validation utilisateur finale en attente.** Le test live OpenCode Go n'a
> pas été exécuté faute de clé. M8 (GitHub Actions CI/CD) a ses Lots 0 et 1 livrés ;
M9 (Terraform/AWS) est planifié.
>
> Chaque milestone doit être validé avant de passer au suivant. Claude Code ne doit pas
> anticiper un milestone ultérieur sans demande explicite.

## État réel des milestones

| Milestone | Statut | Preuve / limite |
|---|---|---|
| M0 — Cadrage | **Terminé et validé** | Documentation, ADR, spécification |
| M1 — Socle Python | **Terminé et validé** | Config, logging, health, tests |
| M2 — Structurizr et modèle C4 | **Terminé et validé** | WAR réel, Java 27 local / 21 Docker |
| M3 — Moteur de règles | **Terminé et validé** | 8 règles YAML, 5 statuts, quality gate |
| M4 — Analyse IA | **Implémenté et validé hors live** | Mock et désactivé testés ; OpenCode Go live non exécuté |
| M5 — Serveur MCP | **Terminé et validé** | stdio, client MCP réel |
| M6 — REST, CLI, reporting | **Terminé et validé** | Contrat JSON 1.0, Markdown, tests ; 1.1 additif au M7 |
| M7 — Interface web | **Validé techniquement ; validation utilisateur en attente** | Vue 3, tests, build, Nginx |
| M8 — GitHub Actions CI/CD | **Lots 0/1 livrés ; validation GitHub en attente** | Workflow qualité/tests/build, JSON d'évaluation |
| M9 — Terraform/AWS | **Planifié** | Aucun code livré |

---

## 1. Méthode

- Travail par milestones indépendants.
- Approche TDD : comportement attendu, tests, implémentation, refactorisation.
- Chaque milestone produit : code ou documentation, tests, bilan, limites et proposition de commit.
- Aucune dépendance externe obligatoire pour les tests unitaires.
- Les tests IA utilisent un mock.
- Les décisions sont documentées dans les ADR.
- Toute modification d'une décision validée doit être justifiée.

---

## 2. Milestones

### M0 — Cadrage, architecture et documentation

**Objectif :** figer les principes, l'architecture cible, le périmètre du MVP et les conventions de travail.

**Livrables :**

- `CLAUDE.md`
- `README.md`
- `docs/architecture/architecture.md`
- `docs/specifications/mvp.md`
- `docs/roadmap.md`
- `docs/decisions/ADR-001` à `ADR-010`

**Critère de sortie :** validation explicite de l'utilisateur. Aucun code applicatif.

---

### M1 — Socle technique Python

**Objectif :** disposer d'un socle exécutable, testé, typé et maintenable.

**Livrables :**

- Initialisation Git.
- Python 3.13, `uv`, `pyproject.toml`, `uv.lock`.
- Structure hexagonale minimale : domain, application, infrastructure, interfaces, bootstrap.
- Configuration centralisée avec `pydantic-settings`.
- Logging stdlib avec redaction.
- Gestion d'erreurs REST `application/problem+json`.
- Endpoint `GET /health` et alias `GET /api/v1/health`.
- Tests unitaires et d'intégration.
- `.env.example` sans secret.
- Vérification statique des imports entre couches.

**Tests :**

- Test de configuration et de validation.
- Test du logging et de la redaction.
- Test du health endpoint.
- Test des erreurs REST.
- Test statique des règles d'import hexagonal.
- Vérification Ruff, MyPy, pytest.

**Critère de sortie :**

- `uv sync --all-groups` fonctionne.
- Les tests passent sans service externe.
- L'API démarre localement.
- `GET /health` répond avec les informations de configuration.
- Ruff et MyPy passent.
- Aucun secret dans les logs.
- Aucun développement hors périmètre M1.

**Dépendances :** installation de Python 3.13 et `uv`. Aucun runner CI externe n'est requis pour M1. Docker n'est pas requis par les critères M1 ; l'image applicative est reportée au M2 (daemon arrêté).

---

### M2 — Intégration Structurizr et modèle C4

**Statut :** terminé et validé.

**Objectif :** valider un workspace DSL et le convertir en modèle interne.

**Livrables :**

- Installation et épinglage de Structurizr 2026.09.19 (war + Java 21+).
- Workspace de démonstration conforme.
- Workspace non conforme de démonstration.
- Port `WorkspaceLoader`.
- Adaptateur `CliWorkspaceLoader` :
  - `validate -workspace <path>` ;
  - `export -workspace <path> -format json -output <dir>`.
- Mapping JSON → `ArchitectureModel`.
- Conservation des identifiants Structurizr et de la propriété `architecture.id` pour la comparaison.
- Gestion des timeouts, erreurs, taille et fichiers temporaires.
- Export éventuel des vues en Mermaid/PlantUML pour la documentation.
- `Dockerfile` et `docker-compose.yml` : image Python 3.13 + JRE 21 + war Structurizr épinglé.
- Test de démarrage de l'image et du health check.

**Tests :**

- Mapping sur fixtures JSON réelles.
- Test de contrat avec Structurizr réel, marqué `integration` et ignoré si absent.
- DSL invalide → erreur structurée.
- Workspace référencé hors allowlist, chemin absolu, traversée, extension invalide et taille excessive → refus.
- Timeout et échec du processus externe.
- Suite complète exécutée dans l'image Docker avec le WAR réel.

**Critère de sortie :**

- Le WAR est vérifié par SHA-256 et Java 27/21 fonctionne.
- Le modèle C4 interne contient personnes, systèmes, containers, composants, nœuds de déploiement, instances, relations et vues.
- Les identifiants Structurizr et `architecture.id` sont conservés.
- Aucun parser DSL maison.
- Le domaine ne dépend pas de Structurizr.
- Les workspaces de démonstration se chargent ; le DSL invalide est rejeté.
- L'image Docker démarre, répond au health check et charge un workspace réel.

**Dépendances :** Java compatible ; war téléchargé et vérifié ; Docker Desktop démarré pour l'image applicative.

---

### M3 — Moteur de règles

**Statut :** terminé et validé.

**Objectif :** exécuter des règles déterministes configurables.

**Livrables :**

- Schéma YAML enrichi et validation Pydantic stricte.
- `RuleCatalogLoader` / `YamlRuleCatalogLoader`.
- Registre `rule_type → évaluateur`.
- Huit règles : SEC-001, DB-001, API-001, ARCH-001, ARCH-002, ARCH-003, DOC-001, TECH-001.
- Moteur de règles pur, sans I/O.
- Résultats `RuleResult` / `Finding`, synthèse et statut global.
- Quality gate configurable via `rules/quality-gate.yaml`.
- Relations explicites, implicites et de déploiement classifiées.
- Script de démonstration `scripts/evaluate_architecture.py`.
- Exemples conforme, non conforme, incomplet et minimal.

**Tests :**

- Catalogue valide, YAML invalide, champs manquants, doublons, types inconnus, paramètres invalides, quality gate invalide.
- Cas `PASS`, `FAIL`, `INCONCLUSIVE`, `NOT_APPLICABLE`, `ERROR`.
- Relations explicites et implicites.
- Quality gate : CRITICAL, HIGH bloquant/non bloquant, INCONCLUSIVE, ERROR.
- Modèle conforme, non conforme, incomplet, sans relations, éléments externes.
- Ajout d'une règle de test sans modification du moteur.
- Tests d'intégration M3 avec le vrai WAR.

**Critère de sortie :**

- Les règles sont externalisées en YAML.
- Le moteur ne connaît pas le contenu métier des règles.
- Les informations manquantes produisent `INCONCLUSIVE`, pas `FAIL` abusif.
- Le quality gate fonctionne et est configurable.
- Les cinq exemples produisent les résultats documentés.
- Aucune dépendance IA dans le chemin de conformité.

---

### M4 — Analyse IA optionnelle

**Statut :** implémenté et validé hors live (mock, désactivé, grounding, erreurs HTTP).
Le test live OpenCode Go reste une vérification optionnelle non exécutée faute de clé.

**Objectif :** produire une analyse qualitative structurée et traçable, sans dépendance aux tests.

**Livrables :**

- Port `ArchitectureAnalysisProvider`.
- Adaptateur OpenCode Go Chat Completions, modèle `deepseek-v4.1-flash`, URL de base configurable, `httpx2`, sans SDK Anthropic ni API officielle DeepSeek.
- Modèle, URL, timeout, tokens et format de réponse configurables.
- Contexte sûr : expurgation, troncature, omissions signalées, relations implicites étiquetées.
- Prompt système résistant au prompt injection et contexte délimité par un nonce.
- Validation Pydantic stricte du JSON ; `response_format` optionnel.
- Grounding des références contre le modèle C4 et le rapport M3.
- Modes mock déterministe et désactivé.
- Gestion des erreurs, timeouts, rate limits, refus et tokens, sans retry.
- Tests hors réseau et test live `live_ai` opt-in.
- Script `scripts/analyze_architecture.py` et documentation `docs/ai-analysis.md`.

**Tests :**

- Contexte valide, expurgé, tronqué et borné.
- Réponse valide → analyse structurée.
- Réponse invalide ou champ inconnu → erreur contrôlée.
- Composant inventé → `grounding_warnings`, finding non ancré.
- Erreurs HTTP, timeout, rate limit et refus.
- Modes mock et désactivé.
- Isolation M3/M4 : rapport M3 et quality gate inchangés.
- Aucun secret dans les logs.
- Test live explicitement activé, jamais automatique.

**Critère de sortie :**

- L'IA est désactivée par défaut.
- Les contrôles déterministes fonctionnent sans clé API.
- Le mode mock est reproductible sans réseau.
- Une analyse live peut être exécutée manuellement avec accord.
- Les résultats IA restent séparés des résultats déterministes.
- Le test live reste à exécuter avant de valider la compatibilité réelle du fournisseur.

**Dépendances :** clé OpenCode Go pour le test live uniquement.

---

### M5 — Serveur MCP

**Statut :** terminé et validé (M5). Comparaison différée.

**Objectif :** exposer les cas d'utilisation M2, M3 et M4 via un serveur MCP stdio.

**Livrables :**

- Serveur MCP basé sur `mcp` 2.3.0, `MCPServer`, transport stdio.
- Schémas Pydantic d'entrée/sortie et sorties structurées.
- Handlers fins réutilisant `LoadArchitecture`, `EvaluateArchitecture` et `AnalyzeArchitecture`.
- Outils :
  - `load_architecture`
  - `evaluate_architecture`
  - `analyze_architecture`
- `enable_ai` optionnel pour `analyze_architecture`, sans contournement de la configuration globale.
- Annotations read-only.
- Traduction des erreurs en `ToolError`.
- Bootstrap et point d'entrée stdio.
- Documentation de connexion à Claude Code et à un client MCP.
- `get_analysis_report` non exposé faute de persistance.
- `compare_architectures` différé.

**Tests :**

- Appels directs des handlers et mapping.
- Validation des entrées et des schémas.
- Erreurs métier et erreurs inattendues.
- Sécurité des chemins via le résolveur M2.
- Test via client MCP réel (`stdio_client` + `ClientSession`).
- Absence de logique métier dans les handlers.
- Non-régression M2/M3/M4.
- `enable_ai=false` → M4 `SKIPPED` / `AI_DISABLED`, M3 inchangé.

**Critère de sortie :**

- Les trois outils sont exposés avec schémas d'entrée/sortie.
- Les handlers appellent uniquement les cas d'utilisation.
- Le serveur fonctionne sans API REST.
- Le transport stdio est validé par un client MCP.
- Aucun stockage ni outil d'écriture n'est ajouté.

---

### M6 — API REST, CLI et reporting

**Statut :** terminé et validé au M6.

**Objectif :** fournir les interfaces complètes et les rapports.

**Livrables :**

- Endpoints :
  - `POST /api/v1/architectures/load`
  - `POST /api/v1/architectures/evaluate`
  - `POST /api/v1/architectures/analyze`
  - `GET /health` (canonique, déjà M1)
  - `GET /api/v1/health` (alias)
- `?format=json|markdown` ; un Gate `FAIL` reste en HTTP 200.
- Schémas Pydantic, OpenAPI, Problem Details avec code stable.
- CLI `architecture-guardian` :
  - `load`
  - `evaluate`
  - `analyze`
  - `analyze --no-ai`
  - `--format markdown|json`
- Reporting :
  - `ReportDocument` commun REST/CLI ;
  - JSON canonique `schema_version: "1.0"` au M6, **1.1** depuis le M7 (ajout compatible des listes d'éléments et de relations) ;
  - Markdown lisible et échappé ;
  - séparation stricte M3/M4.
- Limite de taille du corps REST et publication Docker sur `127.0.0.1`.
- Tests API, CLI, reporting et intégration avec le WAR réel.

**Tests :**

- Parcours complet conforme / non conforme.
- Validation des entrées et refus des chemins interdits.
- Rapport JSON conforme au schéma et tests de contrat.
- Markdown sans secret, correctement échappé.
- Mêmes résultats via REST, MCP et CLI.
- Codes de sortie CLI 0/1/2/3.
- Absence de double évaluation M3.

**Critère de sortie :**

- Les trois interfaces partagent les mêmes cas d'utilisation.
- Les rapports sont générés et exploitables.
- Aucun accès arbitraire au système de fichiers.
- Documentation API, CLI et reporting à jour.

---

### M7 — Interface Web Vue.js 3 + TypeScript

**Statut :** réalisé et validé techniquement au M7. **Validation utilisateur finale en attente.**

**Objectif :** fournir une interface Web de consultation et de pilotage des analyses.

**Livrables réalisés :**

- Application Vue.js 3 + TypeScript strict, Vite, Pinia, Vue Router, Tailwind CSS 4.
- Vues : Dashboard, Architecture (chargement et exploration C4), Évaluation M3, Analyse
  M4, Rapport, Page introuvable.
- Consommation exclusive de l'API REST M6 ; aucune règle métier dupliquée.
- Affichage séparé des résultats M3 et M4 ; M3 reste autoritaire.
- Consultation du Quality Gate, des findings, des risques et recommandations.
- Export JSON/Markdown généré par le backend, jamais reconstruit dans Vue.
- État de session Pinia sans persistance ; invalidation cohérente entre chargement,
  évaluation et analyse.
- Navigation C4 par identifiant réel, sans correspondance inventée.
- Déploiement Nginx same-origin dans `docker-compose.yml`, sans CORS.
- Tests Vitest, Vue Test Utils et contrôles axe-core ciblés.

**Tests exécutés :**

- Typecheck Vue/TypeScript, ESLint, Prettier `--check`.
- 54 fichiers de test, 244 tests réussis.
- Build Vite de production.
- Construction de l'image web Nginx et intégration réelle avec l'API (health, SPA,
  chargement, M3, M4 mock, 404 problem+json).
- Tests d'accessibilité automatisés ciblés sur le dashboard, l'explorateur C4, M3, M4 et
  le rapport.

**Critère de sortie :**

- L'interface consomme uniquement l'API REST. — **Satisfait**
- M3 reste autoritaire ; M4 reste consultatif. — **Satisfait**
- Aucun secret ou chemin absolu exposé. — **Satisfait**
- Validation utilisateur finale. — **En attente**

**Limites :**

- Aucune authentification, aucun multi-utilisateur, aucun historique.
- Audit RGAA manuel encore à effectuer (contrastes, zoom/reflow, lecteur d'écran).
- Le provider IA mock est la référence ; le live OpenCode Go n'est pas validé.
- La catégorie des règles M3 n'est pas exposée par le contrat ; le filtre correspondant
  n'est pas proposé.

---

### M8 — GitHub Actions CI/CD

**Statut : Lots 0 et 1 livrés ; workflow non exécuté sur GitHub Actions.**

**Objectif :** automatiser les contrôles, les tests, les builds et préparer
l'évaluation continue du moteur IA.

**Livrables réalisés :**

- `.github/workflows/ci.yml`.
- Jobs `quality-python`, `quality-frontend`, `test-python-unit`,
  `test-python-integration`, `test-frontend`, `build-frontend`.
- Build backend Docker manuel via `workflow_dispatch`, sans publication.
- Java 21 + WAR Structurizr pour les tests d'intégration.
- Artifact `frontend-dist`.
- CLI d'évaluation : `--case-ids`, `--json-output`, métadonnées GitHub Actions.
- Documentation `docs/ci.md`.

**Lots suivants :**

- baseline versionnée et comparateur de métriques ;
- smoke d'évaluation IA sur pull request ;
- full planifié et publication des rapports ;
- quality gates IA ;
- juge LLM optionnel.

**Tests :**

- Validation YAML locale et commandes locales.
- Exécution GitHub Actions réelle à confirmer.
- Absence de secrets dans les jobs déterministes.

**Dépendances :** runners GitHub-hosted. La validation locale reste la référence
tant que le workflow n'a pas été exécuté sur GitHub.

---

### M9 — Terraform et infrastructure AWS

**Statut : planifié. Aucun module Terraform n'est livré à ce stade.**

**Objectif :** décrire et provisionner l'infrastructure de déploiement.

**Livrables :**

- Modules Terraform.
- Infrastructure AWS cible.
- Documentation de déploiement et de configuration.
- Aucun secret en clair dans le code ou l'état versionné.

**Tests :**

- `terraform validate` et `terraform plan`.
- Revue de sécurité de la configuration.
- Vérification de l'absence de secrets.

**Critère de sortie :**

- L'infrastructure est reproductible et documentée.
- Les secrets sont fournis par un mécanisme dédié.
- Aucune ressource n'est provisionnée sans validation explicite.

---

## 3. Évolutions hors MVP

| Évolution | Description | Prérequis de conception |
|---|---|---|
| **Architecture Drift** | Comparer l'architecture déclarée avec le code, la configuration et l'infrastructure | Modèle interne indépendant, provenance, port de comparaison extensible |
| **Agent IA avec outils MCP** | Agent capable d'appeler les outils MCP pour enrichir son analyse | Port `ArchitectureAnalysisProvider` stable, outils MCP read-only, validation humaine des écritures |
| **Intégrations externes** | CMDB, référentiels de standards, outils de CI supplémentaires | Ports dédiés, aucun couplage au domaine |
| **Historique des analyses** | Persistance et tendances | Base de données ou stockage objet, décision explicite |

Ces évolutions ne doivent pas être anticipées par du code ou des dépendances dans le MVP.

---

## 4. Risques et dépendances

| Risque | Impact | Mitigation |
|---|---|---|
| Java 27 incompatible avec Structurizr | Blocage M2 | Validé au M2 avec Java 27 ; Java 21 dans Docker |
| Téléchargement du war volumineux | Build/CI plus lent | Cache, image Docker, épinglage et checksum |
| API MCP v2 récente | Compatibilité vérifiée au M5 | Pin `mcp<3`, tests dédiés, client stdio réel, documentation officielle |
| Hallucinations IA | Rapport trompeur | Schéma Pydantic, grounding, séparation des sources |
| Prompt injection | Comportement inattendu | Données non fiables, nonce, aucun outil, sortie structurée |
| Coût IA | Budget | IA opt-in, mock en test, un smoke test contrôlé |
| Endpoint OpenCode Go / `response_format` non vérifiés | Intégration live incertaine | Test `live_ai` explicite ; URL configurable ; JSON + Pydantic strict par défaut |
| Runner GitHub Actions indisponible | M8 non exécutable | Validation locale, workflow prêt à exécuter |
| Docker daemon arrêté | M8 (CI) bloqué | Démarrer Docker Desktop ; images M2–M7 déjà construites et testées |
| Validation utilisateur M7 incomplète | M8 ne doit pas démarrer | Attendre la validation explicite ; ne pas présenter M7 comme validée par l'utilisateur |
| Accessibilité seulement automatisée | Non-conformité RGAA possible | Compléter par un audit manuel contrastes, zoom/reflow et lecteur d'écran |

---

## 5. Décisions encore en attente

Voir la section « Statut des décisions » de [la spécification MVP](specifications/mvp.md) et la section « Décisions encore en attente » de [CLAUDE.md](../CLAUDE.md).
