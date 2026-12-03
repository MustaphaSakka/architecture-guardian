# Serveur MCP — M5

> **Statut :** implémenté et validé au M5. Transport `stdio` uniquement. Le SDK officiel
> `mcp` 2.3.0 est utilisé via `MCPServer`. Les M6 et M7 ne modifient pas les contrats MCP :
> l'interface web M7 consomme REST, pas MCP.

---

## 1. Rôle dans l'architecture

Le serveur MCP est un **adaptateur entrant** :

```text
Claude Code / client MCP
        │  stdio (JSON-RPC)
        ▼
interfaces/mcp
        │  appels de cas d'utilisation
        ▼
application (LoadArchitecture, EvaluateArchitecture, AnalyzeArchitecture)
        ▼
domain
        ▲
        │ implémente les ports
infrastructure (Structurizr, YAML, OpenCode Go)
```

Règles respectées :

- aucun accès direct au moteur de règles depuis les handlers MCP ;
- aucune logique métier dans l'interface ;
- réutilisation de `LoadArchitecture`, `EvaluateArchitecture` et `AnalyzeArchitecture` ;
- assemblage des dépendances dans `bootstrap/mcp.py` ;
- aucun import du SDK MCP dans le domaine ou l'application ;
- M3 reste autoritaire pour la conformité et le quality gate ;
- M4 ne modifie jamais le rapport M3.

---

## 2. SDK et transport

- SDK officiel Python : **`mcp` 2.3.0**, compatible Python 3.13.
- API utilisée : `mcp.server.MCPServer`, `MCPServer.add_tool`, `mcp.types.ToolAnnotations`, `ToolError`.
- Sorties structurées Pydantic : `structured_output=True`.
- Transport : **stdio**.
- Aucun transport HTTP, SSE ou réseau n'est exposé dans ce milestone.
- Les logs applicatifs vont sur `stderr` ; `stdout` reste réservé au protocole MCP.

---

## 3. Outils exposés

### `load_architecture`

Charge et valide un workspace Structurizr DSL avec les protections M2.

Entrée :

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `workspace_path` | string | oui | Chemin relatif à `GUARDIAN_WORKSPACE_ROOT`, extension `.dsl` |

Sortie principale :

- `workspace_id`, `workspace_name` ;
- `c4.element_count`, `c4.relationship_count`, `c4.view_count` ;
- `c4.elements_by_type` ;
- `c4.views` (`key`, `name`, `type`, `environment`) ;
- `diagnostics` (`code`, `severity`, `message`, `path`) ;
- `structurizr_version`.

### `evaluate_architecture`

Exécute le moteur déterministe M3 et le quality gate.

Entrée :

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `workspace_path` | string | oui | Chemin relatif à `GUARDIAN_WORKSPACE_ROOT`, extension `.dsl` |

Sortie principale :

- `global_status` ;
- `quality_gate` (`status`, `blocking_severities`, `blocking_rule_ids`, `fail_on_inconclusive`, `reason`) ;
- `summary` (`rules_evaluated`, `passed`, `failed`, `inconclusive`, `not_applicable`, `errors`, `violations_by_severity`) ;
- `results` : règle, statut, sévérité, message, description, recommandation, findings, éléments/relations ;
- `diagnostics`, `disabled_rule_ids`, `structurizr_version`.

M3 est l'autorité pour la conformité. Aucun outil MCP ne peut modifier ses résultats.

### `analyze_architecture`

Exécute M3, puis l'analyse qualitative M4, sans modifier M3 ni le quality gate.

Entrée :

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `workspace_path` | string | oui | Chemin relatif à `GUARDIAN_WORKSPACE_ROOT`, extension `.dsl` |
| `enable_ai` | boolean ou null | non | `false` désactive M4 pour cet appel. `true` ne peut pas activer l'IA si la configuration globale la désactive. `null` utilise la configuration. |

Sortie principale :

- `m3_summary` : statut global, statut du gate, nombre de règles, échecs, règles bloquantes ;
- `analysis` :
  - `status`, `summary`, `overall_assessment`, `error_code`, `error_message` ;
  - `metadata` : fournisseur, modèle, prompt, tokens, `finish_reason`, diagnostics de contexte ;
  - `risks` : sévérité, confiance, références C4/M3, preuves, recommandation, `grounded` ;
  - `recommendations` ;
  - `observations`, `hypotheses`, `missing_information` ;
  - `grounding_warnings`, `context_warnings`.

Une analyse M4 `FAILED` ou `SKIPPED` reste une réponse MCP structurée : le statut et le code d'erreur sont dans `analysis`, pas dans une erreur de transport.

### `get_analysis_report`

**Non exposé dans le MVP.**

Il n'existe aucun mécanisme de persistance des rapports M4. Les rapports sont retournés directement par `analyze_architecture`. Exposer `get_analysis_report` nécessiterait un stockage ou un cache avec un identifiant d'analyse, ce qui ajouterait une complexité et une surface de sécurité non justifiées.

Évolution future possible, si un besoin fonctionnel est démontré :

- port `AnalysisReportStore` ;
- identifiant d'analyse stable ;
- rétention et purge explicites ;
- outil MCP `get_analysis_report(analysis_id)`.

---

## 4. Lancement du serveur

Installation :

```powershell
uv sync --all-groups
```

Lancement stdio demandé par un client :

```powershell
uv run python -m architecture_guardian.interfaces.mcp
```

Alias équivalent :

```powershell
uv run python -m architecture_guardian.mcp_server
```

Le serveur attend le protocole MCP sur `stdin`/`stdout`. Il ne faut pas le lancer manuellement pour une utilisation interactive sans client MCP.

Dans l'image Docker applicative (tag libre, par exemple `architecture-guardian:local`) :

```powershell
docker run --rm -i architecture-guardian:local python -m architecture_guardian.interfaces.mcp
```

Cette commande a été testée avec un client MCP stdio réel dans les conteneurs M5 à M7.

---

## 5. Configuration Claude Code

Exemple de `.mcp.json` à la racine du projet :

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

Ajout via la CLI Claude Code :

```powershell
claude mcp add --transport stdio architecture-guardian `
  -- uv --directory "C:\chemin\vers\ARCHITECTURE GUARDIAN" `
  run python -m architecture_guardian.interfaces.mcp
```

Notes :

- `uv --directory` garantit que le projet, `.venv` et les chemins `architecture/`, `rules/`, `tools/` sont résolus correctement.
- `GUARDIAN_AI_ENABLED=false` est le défaut. Pour une analyse live, configurer l'IA et la clé dans l'environnement du serveur ; ne jamais écrire la clé dans `.mcp.json`.
- Le timeout élevé couvre Structurizr et une éventuelle analyse IA.
- Le serveur écrit les logs sur `stderr` ; `stdout` reste le canal MCP.

---

## 6. Exemple d'utilisation

Dans Claude Code :

> Charge `workspace.dsl` avec `load_architecture`, exécute `evaluate_architecture`, puis lance `analyze_architecture` avec `enable_ai=false`. Résume séparément les résultats M3 et M4 et indique si le quality gate est PASS ou FAIL.

Ou :

> Utilise le serveur Architecture Guardian pour identifier les risques architecturaux du workspace `examples/interventions-non-compliant.dsl`. M3 reste l'autorité pour la conformité ; précise les risques M4 non ancrés.

Le client peut appeler les outils dans cet ordre :

1. `load_architecture`
2. `evaluate_architecture`
3. `analyze_architecture`

`analyze_architecture` recharge et réévalue le workspace ; il ne dépend pas d'un cache entre appels.

---

## 7. Sécurité

- Le chemin est transmis tel quel au résolveur M2 : chemins absolus, traversée `..`, extensions non `.dsl` et fichiers hors racine sont refusés.
- Aucun shell n'est construit à partir d'une entrée utilisateur.
- Les outils sont read-only : `readOnlyHint=True`, `destructiveHint=False`, `openWorldHint=False`.
- Aucun outil d'écriture ou de modification de l'architecture.
- Aucune clé API dans les réponses, logs ou erreurs.
- Les erreurs métier sont traduites en `ToolError` avec un code stable et un message sûr.
- Les exceptions inattendues sont masquées derrière un message générique ; seul le type est journalisé.
- Les contenus d'architecture restent des données non fiables.
- L'IA est désactivée par défaut et ne peut pas être forcée par `enable_ai=true` si la configuration globale la désactive.

---

## 8. Tests

Tests unitaires :

```powershell
uv run pytest tests/unit/mcp -q
```

Ils couvrent :

- mapping `load_architecture`, `evaluate_architecture`, `analyze_architecture` ;
- schémas et annotations des outils ;
- validation des entrées ;
- erreurs métier et erreurs inattendues ;
- sécurité des chemins via le vrai résolveur M2 ;
- absence de `get_analysis_report`.

Test d'intégration stdio :

```powershell
uv run pytest tests/integration/mcp -q
```

Il lance le vrai serveur avec `stdio_client`, initialise une `ClientSession`, liste les outils, charge et évalue `workspace.dsl`, exécute `analyze_architecture` avec `enable_ai=false`, et vérifie le refus d'un chemin absolu. Il est marqué `integration` et nécessite le WAR Structurizr et Java.

Suite complète :

```powershell
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
uv lock --check
```

---

## 9. Limites connues

- Transport `stdio` uniquement ; aucun serveur MCP HTTP/SSE.
- Aucune persistance de rapport, donc pas de `get_analysis_report`.
- `compare_architectures` n'est pas exposé ; la comparaison reste une évolution différée.
- Le reporting est livré au M6 pour REST et la CLI, et consommé par l'interface web M7 ;
  il n'est pas exposé comme outil MCP.
- `analyze_architecture` recharge et réévalue le workspace à chaque appel.
- L'analyse IA reste optionnelle et dépend de la configuration M4.
- Les annotations déclarent `openWorldHint=False` conformément à la politique projet ; l'accès IA est désactivé par défaut et ne modifie jamais l'architecture.
- `openWorldHint=False` décrit la configuration livrée par défaut (IA désactivée). Si l'IA live est activée, `analyze_architecture` effectue un appel externe vers OpenCode Go ; la pertinence de l'annotation devra alors être réévaluée. Cette décision est en attente et n'a pas été modifiée au M5.
- Les outils retournent les informations nécessaires à la décision, pas le modèle C4 complet.

---

## 10. Références

- [ADR-005](decisions/ADR-005-serveur-mcp.md)
- [Architecture logicielle](architecture/architecture.md)
- [Spécification MVP](specifications/mvp.md)
- [Documentation de l'analyse IA](ai-analysis.md)
- [SDK MCP Python](https://github.com/modelcontextprotocol/python-sdk)
- [Documentation MCP](https://modelcontextprotocol.io/)
