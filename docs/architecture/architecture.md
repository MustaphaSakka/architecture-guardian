# Architecture cible — Architecture Guardian

> **Statut :** architecture cible validée au Milestone 0. Les Milestones 1 à 6 sont réalisés ; le M5 fournit le serveur MCP stdio, et le M6 fournit l'API REST, la CLI et le reporting JSON/Markdown. Le Milestone 7 n'est pas démarré.
> Les choix marqués « à vérifier » ou « sous réserve » doivent être confirmés aux milestones concernés.

---

## 1. Objectifs et contraintes

### Objectifs

- Charger et valider un workspace Structurizr DSL sans parser DSL maison.
- Convertir le modèle exporté en un modèle C4 interne indépendant de Structurizr.
- Exécuter des règles de conformité déterministes, configurables en YAML.
- Produire un rapport JSON canonique et un rapport Markdown lisible ; le HTML est différé.
- Fournir une analyse qualitative optionnelle via OpenCode Go et DeepSeek V4.1 Flash, sans jamais remplacer les contrôles déterministes.
- Exposer les mêmes cas d'utilisation via REST, MCP et CLI.
- Intégrer les contrôles dans GitLab CI/CD.

### Contraintes

- Domaine sans dépendance à FastAPI, Structurizr, OpenCode Go, SDK IA, client HTTP ou MCP.
- Aucun accès arbitraire au système de fichiers.
- Aucun secret dans les logs, rapports ou artifacts.
- Aucune persistance en base dans le MVP.
- Aucune dépendance externe obligatoire pour les tests unitaires.
- Aucune complexité d'agent autonome dans le MVP.

---

## 2. C4 — System Context

```mermaid
C4Context
  title Architecture Guardian — System Context

  Person(architect, "Architecte", "Définit, versionne et vérifie l'architecture")
  System_Ext(mcp_client, "Client MCP", "Claude Code ou autre client compatible MCP")
  System(guardian, "Architecture Guardian", "Valide un modèle C4, exécute des règles déterministes, produit un rapport et une analyse IA optionnelle")

  System_Ext(structurizr, "Structurizr", "Outil officiel : validation du DSL et export JSON")
  System_Ext(opencode, "API OpenCode Go", "Analyse qualitative optionnelle via DeepSeek V4.1 Flash")
  System_Ext(gitlab, "GitLab CI", "Exécution automatisée des contrôles et publication des rapports")

  Rel(architect, guardian, "Utilise via REST, MCP ou CLI")
  Rel(mcp_client, guardian, "Appelle les outils MCP en lecture seule")
  Rel(guardian, structurizr, "Valide le DSL et exporte le workspace en JSON")
  Rel(guardian, opencode, "Appel Chat Completions unique, uniquement si l'IA est activée")
  Rel(gitlab, guardian, "Exécute validate, analyze et report")
```

---

## 3. C4 — Containers

```mermaid
C4Container
  title Architecture Guardian — Containers

  Person(architect, "Architecte", "Utilisateur principal")

  Container(rest, "API REST", "FastAPI", "Expose les cas d'utilisation en HTTP/JSON")
  Container(mcp, "Serveur MCP", "SDK MCP Python (MCPServer, stdio)", "Expose les cas d'utilisation aux clients MCP")
  Container(cli, "CLI", "Python", "Exécution locale et CI")

  Container(core, "Cœur applicatif", "Python", "Domaine, cas d'utilisation, ports, services")

  Container(files, "Fichiers", "Système de fichiers", "Workspaces DSL, règles YAML, rapports JSON/Markdown")

  System_Ext(structurizr, "Structurizr", "Validation et export JSON")
  System_Ext(opencode, "API OpenCode Go", "Analyse IA optionnelle")

  Rel(architect, rest, "Appels HTTP")
  Rel(architect, mcp, "Outils MCP")
  Rel(architect, cli, "Commandes")
  Rel(rest, core, "Appelle les cas d'utilisation")
  Rel(mcp, core, "Appelle les cas d'utilisation")
  Rel(cli, core, "Appelle les cas d'utilisation")
  Rel(core, structurizr, "Subprocess sans shell")
  Rel(core, opencode, "Chat Completions via httpx2, si activé")
  Rel(core, files, "Lecture allowlistée / écriture des rapports")
```

---

## 4. Architecture hexagonale

```mermaid
flowchart TB
  subgraph Interfaces
    API[API REST FastAPI]
    MCP[Serveur MCP]
    CLI[CLI]
  end

  subgraph Application
    UC[Cas d'utilisation]
    PORTS[Ports]
    SERVICES[Services applicatifs]
  end

  subgraph Domain
    MODEL[Modèle C4]
    RULES[Règles et résultats]
    ANALYSIS[Analyse et rapport]
  end

  subgraph Infrastructure
    STRUCT[Adaptateur Structurizr]
    YAML[Adaptateur règles YAML]
    AI[Adaptateur OpenCode Go / mock / désactivé]
    REPORT[Adaptateur reporting]
    CONFIG[Configuration / logging]
  end

  API --> UC
  MCP --> UC
  CLI --> UC
  UC --> MODEL
  UC --> RULES
  UC --> ANALYSIS
  UC --> PORTS
  UC --> SERVICES

  STRUCT -. "implémente" .-> PORTS
  YAML -. "implémente" .-> PORTS
  AI -. "implémente" .-> PORTS
  REPORT -. "implémente" .-> PORTS
```

### Responsabilités des couches

| Couche | Responsabilité | Ne doit pas |
|---|---|---|
| **Domain** | Modèle C4, value objects, règles, résultats, analyse, rapport | Connaître FastAPI, Structurizr, OpenCode Go, SDK IA, client HTTP, MCP, Pydantic |
| **Application** | Cas d'utilisation, ports, orchestration, politiques | Appeler un adaptateur concret |
| **Infrastructure** | Implémenter les ports : Structurizr, YAML, OpenCode Go, reporting, config, logging | Contenir des règles métier |
| **Interfaces** | Valider les entrées, appeler les cas d'utilisation, mapper les sorties | Dupliquer une règle ou un calcul métier |
| **Bootstrap** | Assembler les dépendances et les adaptateurs | Contenir de la logique métier |

### Règle de dépendance

```text
interfaces ──► application ──► domain
                    ▲
                    │ implémente les ports
              infrastructure
```

- Le domaine n'importe que la bibliothèque standard.
- L'application définit les ports ; l'infrastructure les implémente.
- Les interfaces dépendent de l'application, jamais de l'infrastructure.
- Le bootstrap est le seul composition root.

---

## 5. Modèle de domaine

### Agrégat principal

`ArchitectureModel` représente le workspace chargé :

- `name`, `description`, `metadata` ;
- `elements` : personnes, systèmes, containers, composants ;
- `relationships` : source, destination, description, technologie, tags, propriétés ;
- `views` : vues C4 présentes (system context, container, etc.) ;
- `source` : provenance (workspace logique, hash, outil, version).

### Value objects

- `ElementId`, `RelationshipId`, `ViewKey` ;
- `StableElementId` / `StableRelationshipId` : identité de comparaison avec provenance (`EXPLICIT_ID`, `STRUCTURIZR_ID`, `NATURAL_KEY`) ;
- `ElementType` : `PERSON`, `SOFTWARE_SYSTEM`, `CONTAINER`, `COMPONENT`, `DEPLOYMENT_NODE`, `CONTAINER_INSTANCE` ;
- `ViewType` : `SYSTEM_CONTEXT`, `CONTAINER`, `COMPONENT`, `DEPLOYMENT` ;
- `Diagnostic` : code stable, sévérité, message, chemin JSON ;
- `Technology`, `Protocol` ;
- `Severity` : `INFO`, `LOW`, `MEDIUM`, `HIGH`, `CRITICAL` ;
- `RuleId`, `RuleStatus` ;
- `WorkspaceHash`.

### Règles et résultats

- `RuleDefinition` : métadonnées de la règle (id, name, description, version, owner, dates, standard, category, rule_type, severity, enabled, parameters, recommendation).
- `Rule` : protocole d'évaluation pure, sans I/O.
- `RuleResult` : rule_id, severity, status, message, élément/relation concerné, preuve, champs manquants, recommandation.
- `ValidationReport` : résultats + synthèse + politique de qualité.

### Analyse et rapport

- `ArchitectureAnalysisRequest` : contexte typé, expurgé et borné (workspace, éléments, relations, résultats M3, avertissements).
- `ArchitectureAnalysisReport` : statut, synthèse, évaluation globale, risques, recommandations, observations, hypothèses, informations manquantes, avertissements de contexte et de grounding, métadonnées.
- `ArchitectureRisk` : identifiant, titre, description, sévérité, confiance, éléments/relations affectés, règles liées, preuves, recommandation, `grounded`.
- `ArchitectureRecommendation` : identifiant, titre, description, priorité, risques/règles liés, références, preuves, `grounded`.
- `EvidenceReference` : source (`MODEL_OBSERVATION` / `M3_RULE_RESULT` / `AI_INFERENCE`), description, élément, relation, règle.
- `ArchitectureComparison` : éléments et relations ajoutés, supprimés, modifiés, ainsi que les `possible_renames` ambigus.

### Règles et évaluation

- `RuleDefinition` : métadonnées YAML normalisées, sévérité, activation, paramètres.
- `Rule` : protocole d'évaluation pure.
- `RuleResult` : statut, sévérité, message, recommandation, findings et contexte.
- `Finding` : sujet `ELEMENT`, `RELATIONSHIP`, `ARCHITECTURE` ou `RULE`.
- `RelationshipOrigin` / `RelationshipScope` : explicite, implicite, déploiement, toutes.
- `QualityGatePolicy` / `QualityGateResult` : politique et décision de gate.
- `EvaluationSummary` / `EvaluationReport` : compteurs, statut global et traçabilité.

---

## 6. Ports et adaptateurs

| Port | Responsabilité | Adaptateur MVP |
|---|---|---|
| `ArchitectureLoader` | Valider, exporter et charger un workspace en modèle interne | `StructurizrArchitectureLoader` + `JsonWorkspaceMapper` |
| `RuleCatalogLoader` | Charger et valider le catalogue YAML | `YamlRuleCatalogLoader` + `RuleRegistry` |
| `ArchitectureAnalysisProvider` | Produire une analyse qualitative à partir d'un contexte sûr | `OpenCodeGoArchitectureAnalysisProvider`, `MockArchitectureAnalysisProvider`, `DisabledArchitectureAnalysisProvider` |
| `ReportRenderer` | Rendre un `ReportDocument` en JSON ou Markdown | `JsonReportRenderer`, `MarkdownReportRenderer` |
| `ReportWriter` / `Clock` / `IdGenerator` | Écriture de fichiers et identifiants de rapport | Non implémentés en M6 ; persistance différée |

### Règles d'implémentation

- Les ports sont des `Protocol` dans `application/ports/`.
- Les adaptateurs sont dans `infrastructure/`.
- Les erreurs d'infrastructure sont traduites en erreurs applicatives explicites.
- Aucun type Structurizr, OpenCode Go, `httpx2`, Pydantic ou MCP ne traverse un port.
- L'`ArchitectureLoader` encapsule totalement Structurizr : le domaine ne sait pas que Structurizr existe.
- Le use case `LoadArchitecture` dépend uniquement du port `ArchitectureLoader`.
- Le use case `EvaluateArchitecture` dépend de `ArchitectureLoader`, `RuleCatalogLoader`, `RuleEngine` et `QualityGateEvaluator`.
- Le use case `AnalyzeArchitecture` dépend de `ArchitectureAnalysisProvider`, `AnalysisContextBuilder` et `AnalysisGroundingValidator`.
- Le domaine des règles et de l'analyse ne dépend ni de PyYAML, ni de Pydantic, ni de Structurizr, ni d'un SDK IA.

---

## 7. Flux principaux

### 7.1 Validation déterministe

```text
Interface / script
  → cas d'utilisation LoadArchitecture
  → ArchitectureLoader.load(source)
      → résolution sécurisée du chemin .dsl
      → Structurizr validate (subprocess sans shell)
      → Structurizr export -format json
      → JsonWorkspaceMapper.map_json_text(...)
      → ArchitectureModel + diagnostics
  → LoadedArchitecture
```

Le chargement et le mapping sont opérationnels au M2. L'évaluation déterministe est opérationnelle au M3.

### 7.2 Analyse qualitative M4

```text
EvaluateArchitecture (M3)
  → EvaluationReport (immuable)
  → AnalyzeArchitecture (M4)
      → AnalysisContextBuilder
          → contexte typé, expurgé, tronqué, borné
      → ArchitectureAnalysisProvider.analyze(request)
          → Disabled | Mock | OpenCode Go
              → un appel Chat Completions sans état
              → JSON validé par Pydantic strict
      → AnalysisGroundingValidator
          → références vérifiées contre le modèle C4 et le rapport M3
          → grounded calculé par l'application
  → ArchitectureAnalysisReport (séparé de M3)
```

- M3 reste autoritaire pour les règles, le statut global et le quality gate.
- M4 ne modifie jamais `EvaluationReport`, `RuleResult` ou `QualityGateResult`.
- Une erreur M4 est isolée et ne change jamais le gate M3.
- Le mode mock est déterministe et sans réseau ; le mode désactivé retourne `SKIPPED`.
- Le contexte est délimité par un nonce aléatoire ; aucun outil n'est exposé au modèle.

### 7.3 Comparaison déterministe

```text
WorkspaceLoader.load(base)
WorkspaceLoader.load(target)
  → CompareArchitectures
      → résolution des identités (architecture.id, puis id Structurizr, puis clé naturelle)
      → diff éléments (ajout / suppression / modification / possible_renames)
      → diff relations (ajout / suppression / modification / possible_renames)
  → ArchitectureComparison
```

- Le même cas d'utilisation est exposé par REST (`POST /compare`), MCP (`compare_architectures`) et la CLI (`compare`).
- Un renommage avec identifiant stable est une modification.
- Sans identifiant stable, les paires ambiguës sont signalées dans `possible_renames` avec une confiance faible ; elles ne sont pas fusionnées silencieusement.
- Aucune IA, aucune analyse sémantique dans le MVP.

### 7.4 Rapport

```text
LoadedArchitecture | EvaluationReport (M3) | ArchitectureAnalysisReport (M4)
  → ReportBuilder (références, aucune copie métier)
  → ReportDocument
  → ReportService + ReportRenderer injecté
      → JsonReportRenderer     (schema_version 1.0)
      → MarkdownReportRenderer (contenu échappé)
  → stdout (CLI) ou réponse HTTP (REST)
```

- Le reporting ne recharge ni ne réévalue l'architecture.
- Les sections M3 (`deterministic_validation`) et M4 (`ai_analysis`) restent séparées.
- Aucun fichier de rapport n'est écrit et aucune persistance n'est introduite.
- Le HTML dérivé prévu par ADR-009 est différé ; ADR-012 retient Markdown pour le M6.

### 7.5 Mapping Structurizr → modèle interne

Le JSON officiel Structurizr est traité comme une donnée externe non fiable :

- `model.people` → `PERSON` ;
- `model.softwareSystems` → `SOFTWARE_SYSTEM` ;
- `softwareSystems[].containers` → `CONTAINER`, parent = système ;
- `containers[].components` → `COMPONENT`, parent = container ;
- `model.deploymentNodes` → `DEPLOYMENT_NODE` ;
- `deploymentNodes[].containerInstances` → `CONTAINER_INSTANCE`, parent = nœud, `instance_of_id` = container ;
- relations imbriquées sous les éléments et relations de déploiement → `Relationship` ;
- `systemContextViews`, `containerViews`, `componentViews`, `deploymentViews` → `View`.

Données conservées : identifiants Structurizr, `architecture.id`, type, nom, description, technologie, tags, propriétés, parent, environnement, nombre d'instances de nœud, `instanceId`, relations source/destination, identifiants de vues.

Diagnostics structurés : `MISSING_ARCHITECTURE_ID`, `MISSING_TECHNOLOGY`, `MISSING_DESCRIPTION`, `UNSUPPORTED_ELEMENT_COLLECTION`, `UNSUPPORTED_VIEW_COLLECTION`, `UNSUPPORTED_FIELD`, `UNMAPPED_DOCUMENTATION`, `UNMAPPED_CONFIGURATION`.

Limites : les collections `customElements` et `softwareSystemInstances` ne sont pas mappées ; la documentation et la configuration Structurizr ne sont pas dupliquées ; les propriétés visuelles des vues (positions, styles, `automaticLayout`, flags de frontières) ne sont pas mappées ; les identifiants Structurizr ne sont pas garantis stables entre exports, d'où la convention `architecture.id`.

### 7.6 Évaluation déterministe

```text
Script / future interface
  → EvaluateArchitecture
      → ArchitectureLoader.load(source)
      → RuleCatalogLoader.load()
      → filtrage des règles enabled
      → RuleEngine.evaluate(model, rules)
          → un RuleResult par règle
          → exception d'évaluateur → RuleResult ERROR
      → EvaluationSummary.from_results
      → QualityGateEvaluator.evaluate(results, policy)
  → EvaluationReport
```

- Les relations implicites restent dans le modèle mais sont exclues par défaut des règles de relations (`relationship_scope: EXPLICIT`).
- Les erreurs d'exécution deviennent des résultats `ERROR` et bloquent toujours le gate.
- Le statut global est distinct du quality gate.
- Aucun appel IA dans ce flux.

### 7.7 Flux MCP

```text
Client MCP (stdio)
  → MCPServer
      → handler load_architecture
          → LoadArchitecture
      → handler evaluate_architecture
          → EvaluateArchitecture
      → handler analyze_architecture
          → EvaluateArchitecture
          → AnalyzeArchitecture
  → sorties Pydantic structurées
```

- Le serveur MCP est un adaptateur entrant ; il ne contient aucune logique métier.
- Les handlers valident les entrées, appellent un cas d'utilisation, mappent le résultat et traduisent les erreurs en `ToolError`.
- `analyze_architecture` réutilise le rapport M3 produit par `EvaluateArchitecture` et ne le modifie pas.
- `enable_ai=false` désactive M4 pour l'appel ; `enable_ai=true` ne peut pas contourner une configuration globale qui désactive l'IA.
- Aucun outil MCP ne modifie le modèle, les règles ou le quality gate.
- `get_analysis_report` n'est pas exposé faute de persistance.
- Les logs vont sur `stderr`, jamais sur `stdout` qui porte le protocole MCP.

### 7.8 Flux REST et CLI

```text
Client HTTP / Terminal
  → route REST ou commande CLI
      → LoadArchitecture | EvaluateArchitecture | AnalyzeArchitecture
          → rapport M3 et/ou M4 existant
      → ReportService
          → ReportBuilder (ReportDocument)
          → JsonReportRenderer | MarkdownReportRenderer
  → réponse HTTP ou stdout
```

- REST et CLI ne contiennent aucune règle métier.
- `analyze` évalue M3 une seule fois, puis transmet ce rapport à M4.
- M4 ne modifie jamais `EvaluationReport`, les findings ou le Quality Gate.
- Un Gate `FAIL` reste un résultat métier (HTTP 200 / code CLI 1).
- Les logs CLI vont sur `stderr` ; le rapport va sur `stdout`.

---

## 8. Sécurité

### Frontières de confiance

| Source | Confiance | Contrôle |
|---|---|---|
| DSL inline / workspace référencé | Non fiable | Taille, extension, allowlist, validation Structurizr |
| Descriptions et propriétés du modèle | Non fiable | Traitées comme données, jamais comme instructions |
| Sortie Structurizr | Non fiable | Parsing strict, timeout, taille bornée |
| Réponse OpenCode Go | Non fiable | JSON Pydantic strict, grounding, suppression des références inconnues |
| Entrées REST/MCP | Non fiable | Pydantic strict, allowlist de chemins |
| Rapports | Sensible | Pas de secrets, pas de chemins absolus, Markdown échappé ; aucun HTML brut |

### Contrôles

- Exécution de Structurizr avec `asyncio.create_subprocess_exec`, sans shell, avec timeout.
- Fichier DSL inline écrit dans un répertoire temporaire nettoyé.
- Références de workspace limitées à `architecture/` (ou racines configurées).
- Taille maximale du DSL et du JSON exporté.
- Secrets en variables d'environnement, `SecretStr`, filtre de redaction.
- Propriétés et textes sensibles expurgés avant appel OpenCode Go.
- Contexte borné, troncatures et omissions signalées.
- Contexte non fiable délimité par un nonce aléatoire ; aucun outil exposé au modèle.
- IA désactivée par défaut ; un seul appel sans état, sans retry.
- `grounded` calculé par l'application, jamais accepté du modèle.
- Aucune clé, aucun en-tête, aucun prompt complet ni réponse complète dans les logs.
- MCP en lecture seule : `read_only_hint=True`, `destructive_hint=False`, `open_world_hint=False`.
- Chemins MCP transmis au résolveur allowlisté M2, sans accès direct au système de fichiers.
- Erreurs MCP traduites en `ToolError` avec un code stable et un message sûr ; exceptions inattendues masquées.
- Aucun outil MCP d'écriture ni de persistance.
- Logs MCP sur `stderr` ; `stdout` réservé au protocole stdio.
- Rapports Markdown échappés ; aucun HTML brut généré.
- REST sans upload ni DSL inline ; corps limité par `GUARDIAN_MAX_REQUEST_BODY_BYTES`.
- API locale liée à `127.0.0.1` ; port Docker publié sur `127.0.0.1` côté hôte.

---

## 9. Déploiement

### Local

- Python 3.13 + `uv`.
- M1 : API FastAPI avec `GET /health` et alias `GET /api/v1/health`.
- Java 21+ et war Structurizr 2026.09.19 à partir du M2.
- API, MCP et CLI lancés depuis le même environnement virtuel aux milestones concernés.
- M4 : analyse IA désactivée par défaut ; mode mock sans clé et sans réseau ; mode OpenCode Go avec `OPENCODE_API_KEY`.
- M5 : serveur MCP lancé en stdio par un client local (`python -m architecture_guardian.interfaces.mcp`) ; aucun port réseau.
- M6 : API REST sur `127.0.0.1:8000` par défaut (`/api/v1/architectures/load|evaluate|analyze`) ; CLI `architecture-guardian`.
- Aucune base de données.

### Docker

Implémenté et testé aux M2/M3/M4/M5/M6. L'image M6 intègre le serveur MCP, la CLI et ses dépendances. Réutilisé par la CI au M8.

- Image applicative basée sur `python:3.13-slim`.
- JRE OpenJDK 21 ajouté à l'image.
- War Structurizr épinglé et vérifié par SHA-256 au build.
- Catalogue `rules/` embarqué et monté en lecture seule dans Compose.
- Utilisateur non-root `guardian`.
- Volumes pour `architecture/`, `rules/` et `reports/`.
- `docker-compose.yml` pour l'exécution locale.
- Healthcheck Docker sur `GET /health`.
- Serveur MCP lançable en stdio dans le conteneur : `docker run --rm -i architecture-guardian:m6 python -m architecture_guardian.interfaces.mcp`.
- CLI lançable dans le conteneur : `docker run --rm architecture-guardian:m6 architecture-guardian evaluate workspace.dsl --format json`.
- Port REST publié uniquement sur `127.0.0.1` côté hôte.
- Taille observée au M6 : environ 1,1 Go (WAR, JRE, MCP et CLI inclus).

### CI/CD

- Pipeline GitLab : build optionnel, lint, test, validate_architecture, analyze_architecture optionnel, generate_report.
- Contrôles déterministes sans clé API.
- Analyse IA uniquement si activée explicitement.
- Artifacts : rapports JSON/Markdown.
- Quality gate par défaut : `CRITICAL` ; `HIGH` configurable.
- Validation locale préalable ; exécution GitLab dès qu'un runner est disponible (M8).

---

## 10. Points d'extension

### 10.1 Architecture Drift

Prévu hors MVP. Pour ne pas bloquer l'évolution :

- le modèle interne reste indépendant de Structurizr ;
- la provenance est conservée dans le modèle et les rapports ;
- la comparaison est isolée dans un cas d'utilisation ;
- de nouveaux ports pourront être ajoutés :
  - `ImplementationModelProvider` (code, configuration, infrastructure) ;
  - `DriftAnalyzer` ;
  - `InfrastructureInventoryProvider`.

Aucun de ces ports n'est implémenté dans le MVP.

### 10.2 Agent IA utilisant des outils MCP

Prévu hors MVP. Le port `ArchitectureAnalysisProvider` permet une future implémentation avec outils MCP sans modifier le domaine ni le cas d'utilisation `AnalyzeArchitecture`. Les outils MCP réutiliseront les mêmes cas d'utilisation. Toute opération modificatrice devra nécessiter une validation humaine explicite.

### 10.3 Nouvelles règles

- Nouvelle instance d'un type existant : YAML uniquement.
- Nouveau type : nouvel évaluateur + enregistrement dans le registre.
- Le moteur d'orchestration ne change pas.

### 10.4 Nouvelles interfaces

Une nouvelle interface (par exemple un client web) doit appeler les cas d'utilisation existants, sans dupliquer la logique métier.

---

## 11. Limites et hypothèses

- Le socle M1 couvre la configuration, le logging, la gestion d'erreurs REST et le health check. Le M2 ajoute le chargement Structurizr et le modèle C4 interne. Le M3 ajoute le moteur de règles déterministe. Le M4 ajoute l'analyse qualitative optionnelle, le contexte sûr et le grounding. Le M5 ajoute le serveur MCP stdio. Le M6 ajoute l'API REST, la CLI `architecture-guardian` et le reporting JSON/Markdown.
- Le MVP consomme le JSON officiel exporté par Structurizr. Les constructions C4 non mappées sont signalées par diagnostics, jamais inventées.
- Les règles travaillent sur le modèle interne, jamais sur le DSL ou le JSON brut.
- Les relations implicites Structurizr sont conservées mais exclues par défaut des règles métier.
- Les règles s'appuient sur des conventions de tags et de propriétés documentées dans la spécification MVP.
- La comparaison est structurelle et déterministe ; elle ne détecte pas de changement sémantique.
- La comparaison privilégie les identifiants stables ; sans identifiant, un renommage peut rester ambigu et est exposé dans `possible_renames`.
- Aucun historique d'analyse n'est persisté.
- L'analyse IA est qualitative et non exhaustive ; elle ne remplace pas une revue d'architecture humaine.
- Le test live OpenCode Go n'a pas été exécuté faute de clé ; le chemin `chat/completions`, le support de `response_format` et les erreurs `429` restent à vérifier.
- L'URL de base fournie diffère de celle publiée dans les métadonnées du modèle ; elle reste configurable.
- Les conditions et limites d'usage d'OpenCode Go s'appliquent à l'usage déployé.
- L'exécution réelle de Structurizr, le mapping JSON et la compatibilité Java ont été validés au M2 avec Java 27 local et Java 21 dans Docker.
- L'API MCP v2 (`MCPServer`, `ToolAnnotations`, `structured_output`, stdio) est validée au M5 par un test client réel.
- Le serveur MCP est limité au transport stdio ; aucun transport HTTP/SSE n'est exposé.
- `get_analysis_report` n'est pas exposé faute de persistance.
- `compare_architectures` et `/compare` ne sont pas implémentés en M6.
- L'API REST M6 n'a pas d'authentification ; elle est destinée à un usage local.
- La disponibilité d'un runner GitLab reste à confirmer ; elle ne bloque pas M1-M7.

---

## 12. Références

- [Spécification MVP](../specifications/mvp.md)
- [Documentation du serveur MCP](../mcp.md)
- [Documentation REST](../rest-api.md)
- [Documentation CLI](../cli.md)
- [Documentation reporting](../reporting.md)
- [Roadmap](../roadmap.md)
- [ADR](../decisions/)
- [CLAUDE.md](../../CLAUDE.md)
