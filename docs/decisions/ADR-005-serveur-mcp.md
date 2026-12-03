# ADR-005 — Serveur MCP avec le SDK officiel Python

- **Statut :** Accepté — implémenté au M5, transport stdio validé par un test client réel
- **Date :** 2026-11-30 (mise à jour de la décision du 2026-11-29)
- **Portée :** interface MCP
- **Décideurs :** équipe Architecture Guardian

---

## Contexte

Architecture Guardian doit exposer ses fonctionnalités à Claude Code et à tout client MCP compatible, sans dupliquer la logique métier des cas d'utilisation partagés.

Contraintes :

- utiliser le SDK MCP Python officiel ;
- outils en lecture/analyse ;
- schémas d'entrée stricts ;
- résultats structurés ;
- gestion des erreurs ;
- serveur autonome, indépendant de l'API REST ;
- réutilisation des cas d'utilisation applicatifs ;
- aucun couplage du domaine ou de l'application au SDK MCP.

## Décision

Utiliser le SDK officiel **`mcp` 2.3.0** avec `MCPServer`.

### API vérifiée

```python
from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from mcp.server.mcpserver.exceptions import ToolError

server = MCPServer(name="architecture-guardian", version="0.1.0")
server.add_tool(
    handler,
    name="load_architecture",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        openWorldHint=False,
    ),
    structured_output=True,
)
server.run("stdio")
```

- `mcp` 2.3.0 est compatible Python 3.13.
- Le transport `stdio` est le seul exposé au M5.
- Les sorties sont des modèles Pydantic (`structured_output=True`).
- Les erreurs métier sont levées via `ToolError`, avec un code stable et un message sûr.
- Le client officiel `stdio_client` + `ClientSession` est utilisé dans le test d'intégration.

### Outils exposés

| Outil | Entrée | Sortie |
|---|---|---|
| `load_architecture` | `workspace_path` | identité du workspace, compteurs C4, types, vues, diagnostics, version Structurizr |
| `evaluate_architecture` | `workspace_path` | statut global, quality gate, synthèse, résultats M3, findings, recommandations, diagnostics |
| `analyze_architecture` | `workspace_path`, `enable_ai` optionnel | résumé M3 compact + rapport M4 complet, métadonnées, risques, recommandations, observations, hypothèses, informations manquantes, avertissements |

### `get_analysis_report`

Non exposé. Aucun mécanisme de persistance ou d'identifiant d'analyse n'existe dans le MVP. Les rapports M4 sont retournés directement par `analyze_architecture`.

Une évolution future pourra ajouter un port `AnalysisReportStore` et un identifiant stable si un besoin fonctionnel est démontré. Aucun stockage n'est ajouté au M5.

### `compare_architectures`

Non exposé dans cette itération M5. La comparaison déterministe reste une évolution documentée, sans impact sur les outils M5 livrés.

### Architecture

- `interfaces/mcp/schemas.py` : schémas Pydantic d'entrée/sortie et mapping.
- `interfaces/mcp/handlers.py` : handlers fins, appels des cas d'utilisation, traduction des erreurs.
- `interfaces/mcp/server.py` : création de `MCPServer`, enregistrement des outils, annotations.
- `interfaces/mcp/__main__.py` : point d'entrée `python -m architecture_guardian.interfaces.mcp`.
- `bootstrap/mcp.py` : composition root et lancement stdio.
- `architecture_guardian/mcp_server.py` : entry point de composition.

### Sécurité

- Les chemins passent par le résolveur allowlisté M2 ; aucun accès direct au système de fichiers dans les handlers.
- Aucun shell construit à partir d'une entrée utilisateur.
- Outils read-only, sans écriture d'architecture.
- Aucune clé API dans les réponses, logs ou erreurs.
- Les exceptions inattendues sont masquées et seuls leurs types sont journalisés.
- Les logs vont sur `stderr` ; `stdout` reste réservé au protocole MCP.
- L'IA reste désactivée par défaut ; `enable_ai=true` ne peut pas contourner la configuration globale.

## Alternatives étudiées

| Alternative | Raison du rejet |
|---|---|
| Ancienne API `FastMCP` v1 | API remplacée par `MCPServer` dans le SDK v2 |
| Serveur JSON-RPC maison | Complexité et non-conformité au standard MCP |
| MCP monté uniquement dans FastAPI | Ne respecte pas l'indépendance du serveur MCP |
| Transport HTTP/SSE au M5 | Surface réseau supplémentaire non nécessaire ; stdio suffit à Claude Code |
| Duplication de la logique dans les handlers | Viole la séparation des responsabilités |
| Persistance immédiate pour `get_analysis_report` | Complexité et stockage non justifiés |
| Outils d'écriture dès le MVP | Risque de modification non contrôlée de l'architecture |

## Conséquences positives

- Interopérabilité avec Claude Code et les clients MCP.
- Une seule logique métier pour REST, MCP et CLI.
- Outils typés, structurés et read-only.
- Serveur autonome, lançable localement.
- Test stdio réel avec le client officiel.
- Séparation M3/M4 conservée : M3 reste autoritaire.

## Conséquences négatives

- Dépendance à une API SDK récente (`mcp` 2.x).
- Le SDK ajoute des dépendances (jsonschema, starlette, uvicorn, etc.).
- Les schémas MCP doivent rester alignés avec les DTO REST.
- Les erreurs doivent être mappées explicitement.
- Pas de persistance, donc pas d'historique de rapports.

## Points de vigilance

- Ne jamais dupliquer une règle ou un calcul dans un handler.
- Ne jamais exposer un outil d'écriture sans validation humaine.
- Limiter les entrées et les chemins autorisés.
- Ne jamais écrire sur `stdout` dans le serveur stdio.
- Vérifier les annotations et les schémas à chaque évolution du SDK.
- Documenter la connexion à Claude Code et à un client MCP générique.

## Vérifications M5

- `mcp` 2.3.0 installé et compatible Python 3.13.
- `MCPServer`, `add_tool`, `ToolAnnotations`, `ToolError`, `structured_output` vérifiés.
- `stdio_client` + `ClientSession` : initialisation, `list_tools`, appels d'outils et erreur de chemin validés.
- Test d'intégration réel sur `workspace.dsl` : 22 éléments, 20 relations, gate PASS, analyse M4 `SKIPPED` avec `enable_ai=false`.
- Suite complète exécutée après ajout du serveur MCP.

## Références

- [Documentation MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [Documentation du serveur MCP](../mcp.md)
- [Spécification MVP](../specifications/mvp.md)
- [Architecture cible](../architecture/architecture.md)
