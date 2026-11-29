# ADR-005 — Serveur MCP avec le SDK officiel Python

- **Statut :** Accepté — compatibilité réelle de l'API v2 à vérifier au Milestone 5
- **Date :** 2026-11-29
- **Portée :** interface MCP
- **Décideurs :** équipe Architecture Guardian

---

## Contexte

Architecture Guardian doit exposer ses fonctionnalités à Claude Code et à tout client MCP compatible, sans dupliquer la logique métier déjà utilisée par l'API REST.

Contraintes :

- utiliser le SDK MCP Python officiel ;
- outils en lecture/analyse ;
- schémas d'entrée stricts ;
- résultats structurés ;
- gestion des erreurs ;
- serveur autonome, indépendant de l'API REST ;
- réutilisation des cas d'utilisation applicatifs.

## Décision

Utiliser le SDK officiel **`mcp` 2.3+** avec `MCPServer` :

```python
from mcp.server import MCPServer

mcp = MCPServer("Architecture Guardian")

@mcp.tool()
def validate_architecture(...) -> ...:
    ...
```

- Transports : `stdio` par défaut, `streamable-http` optionnel.
- Outils :
  - `get_architecture`
  - `validate_architecture`
  - `get_architecture_rules`
  - `analyze_architecture`
  - `compare_architectures`
- Entrées et sorties typées avec Pydantic.
- Annotations `read_only_hint=True`, `open_world_hint=False`.
- Handlers fins : validation, appel du cas d'utilisation, mapping, gestion d'erreur.
- Aucun accès direct au système de fichiers en dehors du résolveur allowlisté.
- Le serveur MCP est lancé par un point d'entrée séparé de l'API REST.
- Les outils de modification de modèle ne sont pas exposés dans le MVP ; toute évolution devra exiger une validation humaine explicite.
- La compatibilité réelle de l'API `MCPServer` et des transports n'est pas validée avant le M5.

## Alternatives étudiées

| Alternative | Raison du rejet |
|---|---|
| Ancienne API `FastMCP` v1 | API remplacée par `MCPServer` dans le SDK v2 |
| Serveur JSON-RPC maison | Complexité et non-conformité au standard MCP |
| MCP monté uniquement dans FastAPI | Ne respecte pas l'indépendance du serveur MCP |
| Duplication de la logique dans les handlers | Viole la séparation des responsabilités |
| Outils d'écriture dès le MVP | Risque de modification non contrôlée de l'architecture |

## Conséquences positives

- Interopérabilité avec Claude Code et les clients MCP.
- Une seule logique métier pour REST, MCP et CLI.
- Outils lisibles et typés.
- Serveur autonome, facile à lancer localement.
- Base pour un futur agent utilisant les outils MCP.

## Conséquences négatives

- Dépendance à une API SDK récente (v2).
- Les transports HTTP ajoutent une surface d'exposition à sécuriser.
- Les schémas MCP doivent rester alignés avec les DTO REST.
- Les erreurs doivent être mappées explicitement.

## Points de vigilance

- Vérifier l'API `MCPServer`, le décorateur `@mcp.tool()` et les transports au M5 ; ne pas les présenter comme validés avant.
- Ne jamais dupliquer une règle ou un calcul dans un handler.
- Ne jamais exposer un outil d'écriture sans validation humaine.
- Limiter les entrées et les chemins autorisés.
- Documenter la connexion à Claude Code et à un client MCP générique.

## Références

- [Documentation MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [Spécification MVP](../specifications/mvp.md)
- [Architecture cible](../architecture/architecture.md)
