# Roadmap — Architecture Guardian

> **Statut :** Milestones 0 à 6 réalisés. Le Milestone 6 (API REST, CLI et reporting JSON/Markdown) est implémenté et couvert par les tests. Le test live OpenCode Go n'a pas été exécuté faute de clé. Le Milestone 7 n'est pas démarré.
> Chaque milestone doit être validé avant de passer au suivant. Claude Code ne doit pas anticiper un milestone ultérieur sans demande explicite.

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

**Dépendances :** installation de Python 3.13 et `uv`. Aucun runner GitLab n'est requis pour M1. Docker n'est pas requis par les critères M1 ; l'image applicative est reportée au M2 (daemon arrêté).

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

**Statut :** terminé et validé. Le test live OpenCode Go reste une vérification optionnelle non exécutée faute de clé.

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

**Statut :** réalisé et testé (M5). Comparaison différée.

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

**Statut :** réalisé et testé au M6. Validation utilisateur finale en attente.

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
  - JSON canonique `schema_version: "1.0"` ;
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

**Objectif :** fournir une interface Web de consultation et de pilotage des analyses.

**Livrables :**

- Application Vue.js 3 + TypeScript.
- Consommation de l'API REST M6.
- Affichage des résultats M3 et M4 séparés.
- Consultation du Quality Gate et des rapports.
- Aucune duplication de logique métier dans le frontend.

**Tests :**

- Tests de composants et de services frontend.
- Parcours conforme / non conforme.
- Affichage des erreurs REST et des états M4 `SKIPPED`/`FAILED`.

**Critère de sortie :**

- L'interface consomme uniquement l'API REST.
- M3 reste autoritaire ; M4 reste consultatif.
- Aucun secret ou chemin absolu exposé.

---

### M8 — GitLab CI/CD

**Objectif :** automatiser les contrôles et publier les rapports.

**Livrables :**

- `.gitlab-ci.yml`.
- Stages :
  - lint ;
  - test ;
  - validate_architecture ;
  - analyze_architecture (optionnel) ;
  - generate_report.
- Image Docker épinglée ou installation reproductible de Structurizr.
- Artifacts JSON/Markdown.
- Quality gate : `CRITICAL` bloquant, `HIGH` configurable.
- Analyse IA optionnelle via variable CI.
- Documentation de la pipeline et des variables.

**Tests :**

- Pipeline locale ou simulation avec la CLI du projet.
- Exécution sans clé API pour les contrôles déterministes.
- Vérification des artifacts.
- Vérification de l'absence de secrets.

**Critère de sortie :**

- Une Merge Request peut exécuter les contrôles déterministes.
- Les rapports sont publiés en artifacts.
- L'analyse IA n'est jamais obligatoire.
- Les secrets sont masqués.

**Dépendances :** runner/registry GitLab. En attendant, la validation locale reste la référence.

---

### M9 — Terraform et infrastructure AWS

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
| Runner GitLab indisponible | M8 non exécutable | Validation locale, pipeline prête à brancher |
| Docker daemon arrêté | M8 (CI) bloqué | Démarrer Docker Desktop ; image M2 déjà construite et testée |

---

## 5. Décisions encore en attente

Voir la section « Statut des décisions » de [la spécification MVP](specifications/mvp.md) et la section « Décisions encore en attente » de [CLAUDE.md](../CLAUDE.md).
