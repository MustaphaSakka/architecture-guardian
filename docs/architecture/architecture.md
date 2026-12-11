# Architecture logicielle — Architecture Guardian

> **Statut :** architecture de référence validée au Milestone 0, **mise à jour pour décrire l'état livré après le M7**. Les Milestones 1 à 7 sont implémentés : M2 (Structurizr et modèle C4), M3 (moteur de règles), M4 (analyse IA optionnelle), M5 (serveur MCP stdio), M6 (REST, CLI, reporting) et M7 (interface web Vue.js).
>
> Cette page décrit en priorité **ce qui existe réellement dans le code**. Les éléments conçus mais non implémentés (comparaison d'architectures, Architecture Drift, agent MCP) sont explicitement marqués **Planifié** ou **Différé**.

---

## 1. Objectifs et contraintes

### Objectifs

- Charger et valider un workspace Structurizr DSL sans parser DSL maison.
- Convertir le modèle exporté en un modèle C4 interne indépendant de Structurizr.
- Exécuter des règles de conformité déterministes, configurables en YAML.
- Produire un rapport JSON canonique et un rapport Markdown lisible ; le HTML est différé.
- Fournir une analyse qualitative optionnelle via OpenCode Go et DeepSeek V4.1 Flash, sans jamais remplacer les contrôles déterministes.
- Exposer les mêmes cas d'utilisation via REST, MCP et CLI.
- Fournir une interface web de consultation et de pilotage, consommant uniquement l'API REST.
- Intégrer les contrôles dans GitHub Actions (M8, Lots 0/1 livrés).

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
  System_Ext(github_actions, "GitHub Actions", "Exécution automatisée des contrôles et publication des rapports")

  Rel(architect, guardian, "Utilise via l'interface web, REST, MCP ou CLI")
  Rel(mcp_client, guardian, "Appelle les outils MCP en lecture seule")
  Rel(guardian, structurizr, "Valide le DSL et exporte le workspace en JSON")
  Rel(guardian, opencode, "Appel Chat Completions unique, uniquement si l'IA est activée")
  Rel(github_actions, guardian, "Exécute les contrôles et les rapports (M8, Lots 0/1)")
```

**État réel :** l'interface web, REST, MCP et CLI sont livrés. Les Lots 0 et 1
de l'intégration GitHub Actions sont livrés (M8) ; le workflow n'a pas encore
été exécuté sur GitHub. L'appel OpenCode Go est implémenté mais n'a pas été
validé en live ; le mode mock est la référence reproductible.

---

## 3. C4 — Containers

Vue par responsabilités : l'utilisateur en entrée, les interfaces alignées, le cœur
applicatif au centre, puis les ressources et services externes. Cette disposition
verticale évite les relations diagonales entre interfaces et cœur.

```mermaid
flowchart TB
  architect["<b>Architecte</b><br/><i>[Person]</i><br/>Utilisateur principal"]

  subgraph Interfaces["Interfaces"]
    direction LR
    web["<b>Interface web</b><br/><i>[Container: Vue.js 3, TypeScript, Nginx]</i><br/>Dashboard, exploration C4, M3, M4, rapport et export"]
    rest["<b>API REST</b><br/><i>[Container: FastAPI]</i><br/>Expose les cas d'utilisation en HTTP/JSON ou Markdown"]
    mcp["<b>Serveur MCP</b><br/><i>[Container: SDK MCP Python (MCPServer, stdio)]</i><br/>Expose les cas d'utilisation aux clients MCP"]
    cli["<b>CLI</b><br/><i>[Container: Python]</i><br/>Exécution locale et CI"]
  end

  core["<b>Cœur applicatif</b><br/><i>[Container: Python]</i><br/>Domaine, cas d'utilisation, ports, services, reporting"]

  subgraph Ressources["Ressources et services externes"]
    direction LR
    files["<b>Fichiers</b><br/><i>[Container: Système de fichiers]</i><br/>Workspaces DSL, règles YAML, rapports générés à la demande"]
    structurizr["<b>Structurizr</b><br/><i>[Software System]</i><br/>Validation et export JSON"]
    opencode["<b>API OpenCode Go</b><br/><i>[Software System]</i><br/>Analyse IA optionnelle"]
  end

  architect -->|Navigateur| web
  architect -->|Outils MCP| mcp
  architect -->|Commandes| cli
  web -->|Appels HTTP same-origin via Nginx| rest
  rest -->|Appelle les cas d'utilisation| core
  mcp -->|Appelle les cas d'utilisation| core
  cli -->|Appelle les cas d'utilisation| core
  core -->|Subprocess sans shell| structurizr
  core -->|Chat Completions via httpx2, si activé| opencode
  core -->|Lecture allowlistée ; aucun rapport persisté| files

  classDef person fill:#08427b,color:#fff,stroke:#052e56,stroke-width:2px
  classDef container fill:#438dd5,color:#fff,stroke:#2e6295,stroke-width:2px
  classDef external fill:#8c8c8c,color:#fff,stroke:#666,stroke-width:2px
  classDef boundary fill:#f7f7f7,color:#333,stroke:#b0b0b0,stroke-dasharray:4 4
  class architect person
  class web,rest,mcp,cli,core,files container
  class structurizr,opencode external
  class Interfaces,Ressources boundary
```

---

## 4. Architecture hexagonale

```mermaid
flowchart TB
  subgraph Interfaces
    WEB[Interface web Vue.js]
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

  WEB --> API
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
| **Frontend** | Afficher et relayer les résultats REST ; conserver l'état de session uniquement | Calculer une règle, un statut, un gate ou reconstruire un rapport métier |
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
- Le frontend M7 n'est pas une couche du cœur Python : c'est un client externe qui
  consomme uniquement l'API REST. Il ne partage aucun type de domaine et ne duplique
  aucune règle métier.
- `tests/unit/test_architecture_imports.py` vérifie statiquement les règles d'import
  entre `domain`, `application`, `infrastructure` et `interfaces`.

---

## 5. Modèle de domaine

Le domaine est composé de `dataclasses` gelées, d'énumérations et de `Protocol`. Il
n'utilise que la bibliothèque standard Python ; aucun modèle Pydantic n'y est défini.

### Agrégat et modèle C4

- `Workspace` : racine d'agrégat chargée. Champs : `id` optionnel (`architecture.id`),
  `name`, `description`, `model` (`ArchitectureModel`) et `metadata`.
- `ArchitectureModel` : `elements`, `relationships`, `views`. Le constructeur vérifie
  l'unicité des identifiants, la cohérence des parents/sources/destinations et des vues.
- `Element` : `id` interne (égal à l'identifiant Structurizr au M2), `structurizr_id`,
  `type`, `name`, `description`, `technology`, `tags`, `properties`, `parent_id`,
  `architecture_id` optionnel, `instance_of_id`, `environment`, `location`, `instances`,
  `instance_id`.
- `Relationship` : `id`, `structurizr_id`, `source_id`, `destination_id`, `description`,
  `technology`, `tags`, `properties`, `architecture_id`, `linked_relationship_id`.
- `View` : `key`, `name`, `type`, `element_ids`, `relationship_ids`,
  `software_system_id`, `container_id`, `environment`.
- `ElementType` : `PERSON`, `SOFTWARE_SYSTEM`, `CONTAINER`, `COMPONENT`,
  `DEPLOYMENT_NODE`, `CONTAINER_INSTANCE`.
- `ViewType` : `SYSTEM_CONTEXT`, `CONTAINER`, `COMPONENT`, `DEPLOYMENT`.
- `Diagnostic` : `code`, `severity`, `message`, `path`. Les codes sont des énumérations
  stables (`MISSING_ARCHITECTURE_ID`, `MISSING_TECHNOLOGY`, `MISSING_DESCRIPTION`, etc.).

Il n'existe pas, dans le code actuel, de value objects séparés `Technology`, `Protocol`,
`WorkspaceHash` ou `StableElementId`. L'identité stable est portée par le champ optionnel
`architecture_id` des éléments et relations.

### Règles et résultats

- `RuleDefinition` : métadonnées de la règle (id, name, description, version, owner,
  dates, standard, category, rule_type, severity, enabled, parameters, recommendation).
- `Rule` : `Protocol` d'évaluation pure, sans I/O.
- `RuleResult` : statut, sévérité, message, description, recommandation,
  `element_ids`, `relationship_ids`, `context`, `findings`.
- `Finding` : sujet `ELEMENT`, `RELATIONSHIP`, `ARCHITECTURE` ou `RULE`, identifiant,
  message et contexte.
- `RelationshipOrigin` / `RelationshipScope` : explicite, implicite, déploiement,
  inconnue / explicite, implicite, déploiement, toutes.
- `QualityGatePolicy` / `QualityGateResult` : politique et décision de gate.
- `EvaluationSummary` / `EvaluationReport` : compteurs, statut global, résultats,
  diagnostics, règles désactivées et version Structurizr.

### Analyse qualitative

- `ArchitectureAnalysisRequest` : contexte typé, expurgé et borné (workspace, éléments,
  relations, résultats M3, avertissements, omissions).
- `ArchitectureAnalysisReport` : statut, synthèse, évaluation globale, risques,
  recommandations, observations, hypothèses, informations manquantes, avertissements de
  contexte et de grounding, métadonnées.
- `ArchitectureRisk` : identifiant, titre, description, sévérité, confiance,
  éléments/relations affectés, règles liées, preuves, recommandation, `grounded`.
- `ArchitectureRecommendation` : identifiant, titre, description, priorité,
  risques/règles liés, références, preuves, `grounded`.
- `EvidenceReference` : source (`MODEL_OBSERVATION` / `M3_RULE_RESULT` /
  `AI_INFERENCE`), description, élément, relation, règle.
- Énumérations : `AnalysisStatus`, `AnalysisSource`, `RiskSeverity`,
  `OverallAssessment`, `AnalysisErrorCode`.

### Comparaison d'architectures — planifiée, non implémentée

Les types `ArchitectureComparison`, `StableElementId` et `StableRelationshipId` ainsi que
le cas d'utilisation `CompareArchitectures` **n'existent pas dans le code livré**. La
stratégie de correspondance est conçue et documentée dans l'ADR-010 et la spécification
MVP ; son implémentation est différée. Aucun endpoint `/compare`, outil MCP
`compare_architectures` ou commande CLI `compare` n'est exposé.

---

## 6. Ports et adaptateurs

| Port | Responsabilité | Adaptateur MVP |
|---|---|---|
| `ArchitectureLoader` | Valider, exporter et charger un workspace en modèle interne | `StructurizrArchitectureLoader` + `JsonWorkspaceMapper` |
| `RuleCatalogLoader` | Charger et valider le catalogue YAML | `YamlRuleCatalogLoader` + `RuleRegistry` |
| `ArchitectureAnalysisProvider` | Produire une analyse qualitative à partir d'un contexte sûr | `OpenCodeGoArchitectureAnalysisProvider`, `MockArchitectureAnalysisProvider`, `DisabledArchitectureAnalysisProvider` |
| `ReportRenderer` | Rendre un `ReportDocument` en JSON ou Markdown | `JsonReportRenderer`, `MarkdownReportRenderer` |
| `ReportWriter` / `Clock` / `IdGenerator` | Écriture de fichiers et identifiants de rapport | **Non implémentés** : aucune persistance, `ReportBuilder` accepte seulement une horloge injectable pour les tests |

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

### 7.3 Comparaison déterministe — **planifiée, non implémentée**

```text
[Planifié — aucun code livré]
LoadArchitecture(base)
LoadArchitecture(target)
  → CompareArchitectures (cas d'utilisation à créer)
      → résolution des identités (architecture.id, puis id Structurizr, puis clé naturelle)
      → diff éléments (ajout / suppression / modification / possible_renames)
      → diff relations (ajout / suppression / modification / possible_renames)
  → ArchitectureComparison (type à créer)
```

- Le même cas d'utilisation serait exposé par REST (`POST /compare`), MCP
  (`compare_architectures`) et la CLI (`compare`).
- Un renommage avec identifiant stable serait une modification.
- Sans identifiant stable, les paires ambiguës seraient signalées dans
  `possible_renames` avec une confiance faible.
- Aucune IA, aucune analyse sémantique dans ce diff.

**État réel :** cette fonctionnalité est absente du code, des tests et des interfaces. La
stratégie de correspondance est seulement conçue (ADR-010, spécification MVP).

### 7.4 Rapport

```text
LoadedArchitecture | EvaluationReport (M3) | ArchitectureAnalysisReport (M4)
  → ReportBuilder (références, aucune copie métier)
  → ReportDocument
  → ReportService + ReportRenderer injecté
      → JsonReportRenderer     (schema_version 1.1)
      → MarkdownReportRenderer (contenu échappé)
  → stdout (CLI) ou réponse HTTP (REST, consommée par l'interface web)
```

- Le reporting ne recharge ni ne réévalue l'architecture.
- Les sections M3 (`deterministic_validation`) et M4 (`ai_analysis`) restent séparées.
- Aucun fichier de rapport n'est écrit et aucune persistance n'est introduite.
- Le HTML dérivé prévu par ADR-009 est différé ; ADR-012 retient Markdown au M6.
- L'interface web M7 n'ajoute aucun rendu métier : elle affiche le rapport REST et, pour
  un export, rappelle explicitement `load`, `evaluate` ou `analyze` avec `?format=json`
  ou `?format=markdown`. Le Markdown est toujours produit par le backend.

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
Script, REST, MCP, CLI ou interface web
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

### 7.9 Flux interface web M7

```text
Navigateur
  → Nginx (fichiers statiques Vue, fallback SPA)
      → /api/* et /health proxyés vers l'API REST
  → vues Vue : Dashboard, Architecture, Évaluation, Analyse, Rapport
      → lectures directes des rapports REST
      → export = nouvel appel REST avec ?format=json|markdown
```

- Le frontend ne contient aucune règle, aucun calcul de statut et aucun Quality Gate.
- L'état de session Pinia n'est pas persisté : un rechargement de page le réinitialise.
- Un nouveau chargement invalide l'évaluation et l'analyse précédentes.
- Une erreur M4 (`SKIPPED`, `FAILED`, `REFUSED`) est affichée comme un résultat partiel,
  sans masquer le rapport M3.
- L'export Markdown est produit par le backend, jamais reconstruit côté navigateur.

---

## 8. Sécurité

### Frontières de confiance

| Source | Confiance | Contrôle |
|---|---|---|
| Workspace référencé (chemin logique `.dsl`) | Non fiable | Taille, extension, allowlist, validation Structurizr |
| Descriptions et propriétés du modèle | Non fiable | Traitées comme données, jamais comme instructions |
| Sortie Structurizr | Non fiable | Parsing strict, timeout, taille bornée |
| Réponse OpenCode Go | Non fiable | JSON Pydantic strict, grounding, suppression des références inconnues |
| Entrées REST/MCP | Non fiable | Pydantic strict, allowlist de chemins |
| Rapports | Sensible | Pas de secrets, pas de chemins absolus, Markdown échappé ; aucun HTML brut |

### Contrôles

- Exécution de Structurizr avec `asyncio.create_subprocess_exec`, sans shell, avec timeout.
- Aucun DSL inline : l'adaptateur reçoit un chemin logique. L'export JSON Structurizr
  est produit dans un répertoire temporaire nettoyé après usage.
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
- REST sans upload ni DSL inline ; corps limité par `GUARDIAN_MAX_REQUEST_BODY_BYTES`
  (défaut 16 384 octets).
- API locale liée à `127.0.0.1` ; ports Docker API et web publiés sur `127.0.0.1` côté hôte.
- Nginx same-origin : aucun CORS, proxy limité à `/api` et `/health`, en-têtes de sécurité
  (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
- Aucune authentification, aucun compte et aucun rôle dans l'API comme dans l'interface web.
  Ne pas exposer l'application sur un réseau non maîtrisé.
- Aucun fichier de rapport n'est écrit ni servi : les exports sont générés à la demande.

---

## 9. Déploiement

### Local

- Python 3.13 + `uv` ; Java 21+ et WAR Structurizr 2026.09.19.
- API FastAPI avec `GET /health` et alias `GET /api/v1/health`.
- API REST sur `127.0.0.1:8000` par défaut (`/api/v1/architectures/load|evaluate|analyze`).
- CLI `architecture-guardian` et serveur MCP stdio lancés depuis le même environnement virtuel.
- M4 : analyse IA désactivée par défaut ; mode mock sans clé et sans réseau ; mode
  OpenCode Go avec `OPENCODE_API_KEY` (non validé en live).
- M7 : frontend Vue servi par Vite sur `127.0.0.1:5173`, proxy `/api` et `/health` vers
  `127.0.0.1:8000` ; aucune CORS.
- Aucune base de données, aucun stockage de rapport.

### Docker

Implémenté et testé aux M2/M3/M4/M5/M6 pour le backend, au M7 pour le frontend.

- Image applicative backend basée sur `python:3.13-slim`.
- JRE OpenJDK 21 ajouté à l'image.
- WAR Structurizr épinglé et vérifié par SHA-256 au build.
- Catalogue `rules/` embarqué et monté en lecture seule dans Compose.
- Utilisateur non-root `guardian`.
- Volumes pour `architecture/`, `rules/` et `reports/`.
- Healthcheck Docker sur `GET /health`.
- Serveur MCP et CLI lançables dans le conteneur backend.
- Image frontend multi-stage `node:24-alpine` → `nginx:1.27-alpine`.
- Service `web` Nginx same-origin, fallback SPA, proxy `/api` et `/health` vers `api:8000`.
- `docker-compose.yml` : `api` publié sur `127.0.0.1:8000`, `web` sur `127.0.0.1:8080`,
  `web` démarré après le healthcheck de `api`.
- Taille observée de l'image backend : environ 1,1 Go (WAR, JRE, MCP et CLI inclus).

### Variables d'environnement principales

| Variable | Défaut | Rôle |
|---|---|---|
| `GUARDIAN_ENVIRONMENT` | `development` | Identité exposée par `/health` |
| `GUARDIAN_HOST` / `GUARDIAN_PORT` | `127.0.0.1` / `8000` | Écoute locale documentée |
| `GUARDIAN_WORKSPACE_ROOT` | `architecture` | Racine allowlistée des workspaces |
| `GUARDIAN_RULES_DIR` | `rules` | Catalogue YAML |
| `GUARDIAN_STRUCTURIZR_WAR_PATH` | `tools/structurizr/…war` | WAR vérifié |
| `GUARDIAN_STRUCTURIZR_TIMEOUT_SECONDS` | `60` (`120` en Docker) | Timeout Structurizr |
| `GUARDIAN_MAX_REQUEST_BODY_BYTES` | `16384` | Limite du corps REST |
| `GUARDIAN_AI_ENABLED` | `false` | Activation explicite de M4 |
| `GUARDIAN_AI_PROVIDER` | `opencode_go` | `opencode_go`, `mock` ou `disabled` |
| `GUARDIAN_AI_MODEL` | `deepseek-v4.1-flash` | Modèle configurable |
| `GUARDIAN_AI_BASE_URL` | `https://opencode.ai/zen/go/v1` | URL de base configurable |
| `OPENCODE_API_KEY` | vide | Secret, jamais commité, requis en live |

Le détail figure dans `.env.example`. Aucune valeur secrète n'est documentée ni versionnée.

### Limites opérationnelles

- Aucune authentification, aucun multi-utilisateur, aucun rate limiting applicatif.
- Aucune persistance : redémarrer un conteneur ne conserve aucun rapport.
- Un seul appel IA par analyse, sans retry ; l'analyse live reste non validée.
- L'image backend est volumineuse à cause du JRE et du WAR.
- Les ports sont publiés sur la boucle locale ; une exposition réseau nécessiterait une
  décision d'authentification préalable.

### CI/CD

- Workflow GitHub Actions **Lots 0/1 livrés** : quality, tests, build frontend,
  build backend Docker manuel optionnel.
- Contrôles déterministes sans clé API ni Langfuse.
- Artifact `frontend-dist` ; rapports JSON d'évaluation préparés pour les lots suivants.
- Aucune évaluation IA, aucun quality gate IA et aucun déploiement dans le workflow actuel.
- Aucune exécution GitHub Actions réelle n'a encore été confirmée ; la validation locale reste la référence.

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

Une nouvelle interface doit appeler les cas d'utilisation existants, sans dupliquer la
logique métier. L'interface web M7 applique déjà ce principe : elle consomme REST et ne
contient aucun calcul de conformité.

---

## 11. Limites et hypothèses

- Le socle M1 couvre la configuration, le logging, la gestion d'erreurs REST et le health
  check. Le M2 ajoute le chargement Structurizr et le modèle C4 interne. Le M3 ajoute le
  moteur de règles déterministe. Le M4 ajoute l'analyse qualitative optionnelle, le
  contexte sûr et le grounding. Le M5 ajoute le serveur MCP stdio. Le M6 ajoute l'API
  REST, la CLI `architecture-guardian` et le reporting JSON/Markdown. Le M7 ajoute
  l'interface web Vue.js et le déploiement Nginx same-origin.
- Le MVP consomme le JSON officiel exporté par Structurizr. Les constructions C4 non
  mappées sont signalées par diagnostics, jamais inventées.
- Les règles travaillent sur le modèle interne, jamais sur le DSL ou le JSON brut.
- Les relations implicites Structurizr sont conservées mais exclues par défaut des règles métier.
- Les règles s'appuient sur des conventions de tags et de propriétés documentées dans la
  spécification MVP.
- La comparaison d'architectures est **conçue mais non implémentée** ; aucun type, cas
  d'utilisation ou endpoint de comparaison n'existe dans le code.
- Aucun historique d'analyse n'est persisté, y compris côté frontend.
- L'analyse IA est qualitative et non exhaustive ; elle ne remplace pas une revue
  d'architecture humaine.
- Le test live OpenCode Go n'a pas été exécuté faute de clé ; le chemin
  `chat/completions`, le support de `response_format` et les erreurs `429` restent à vérifier.
- L'URL de base fournie diffère de celle publiée dans les métadonnées du modèle ; elle
  reste configurable.
- Les conditions et limites d'usage d'OpenCode Go s'appliquent à l'usage déployé.
- L'exécution réelle de Structurizr, le mapping JSON et la compatibilité Java ont été
  validés au M2 avec Java 27 local et Java 21 dans Docker.
- L'API MCP v2 (`MCPServer`, `ToolAnnotations`, `structured_output`, stdio) est validée au
  M5 par un test client réel.
- Le serveur MCP est limité au transport stdio ; aucun transport HTTP/SSE n'est exposé.
- `get_analysis_report` n'est pas exposé faute de persistance.
- `compare_architectures`, `/compare` et la commande CLI `compare` ne sont pas implémentés.
- L'API REST et l'interface web n'ont pas d'authentification ; elles sont destinées à un
  usage local ou à un réseau maîtrisé.
- L'interface web M7 est validée techniquement (typecheck, lint, format, tests, build,
  intégration Nginx) ; sa validation utilisateur finale est en attente.
- Les tests axe-core sont automatisés ; un audit RGAA manuel reste nécessaire.
- L'exécution réelle du workflow GitHub Actions reste à confirmer ; elle ne bloque pas M1-M7.

---

## 12. Références

- [Spécification MVP](../specifications/mvp.md)
- [Documentation du serveur MCP](../mcp.md)
- [Documentation REST](../rest-api.md)
- [Documentation CLI](../cli.md)
- [Documentation reporting](../reporting.md)
- [Documentation de l'interface web](../frontend.md)
- [Roadmap](../roadmap.md)
- [ADR](../decisions/)
- [CLAUDE.md](../../CLAUDE.md)
