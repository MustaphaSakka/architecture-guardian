# Architecture Decision Records

Les ADR documentent les décisions structurantes d'Architecture Guardian. Une décision acceptée ne doit pas être modifiée sans justification et sans mise à jour de l'ADR concerné.

| ADR | Sujet | Statut |
|---|---|---|
| [ADR-001](ADR-001-architecture-hexagonale.md) | Architecture hexagonale et DDD pragmatique | Accepté |
| [ADR-002](ADR-002-structurizr-validation-json.md) | Structurizr officiel, validation DSL et export JSON | Accepté — validé au M2 |
| [ADR-003](ADR-003-regles-deterministes-ia-consultative.md) | Règles déterministes et IA consultative | Accepté |
| [ADR-004](ADR-004-integration-ia-anthropic.md) | Intégration IA via OpenCode Go et DeepSeek V4.1 Flash | Accepté — implémenté au M4 ; live non exécuté |
| [ADR-005](ADR-005-serveur-mcp.md) | Serveur MCP avec le SDK officiel Python | Accepté — implémenté et testé en stdio (M5) |
| [ADR-006](ADR-006-pas-de-persistance-mvp.md) | Aucune persistance en base dans le MVP | Accepté |
| [ADR-007](ADR-007-python-uv-docker.md) | Python 3.13, uv et image Docker reproductible | Accepté — Python/uv et Docker validés |
| [ADR-008](ADR-008-securite-gouvernance.md) | Sécurité et gouvernance par conception | Accepté |
| [ADR-009](ADR-009-rapport-tracabilite.md) | Rapport JSON canonique et HTML dérivé | Accepté — amendé par ADR-012 (Markdown en M6) |
| [ADR-010](ADR-010-comparaison-deterministe.md) | Comparaison déterministe de deux architectures | Accepté |
| [ADR-011](ADR-011-moteur-regles-extensible.md) | Moteur de règles extensible et relations Structurizr | Accepté |
| [ADR-012](ADR-012-interfaces-rest-cli-reporting.md) | Interfaces REST, CLI et reporting JSON/Markdown du M6 | Accepté — implémenté au M6 ; amendé au M7 (schema 1.1) |
| [ADR-013](ADR-013-interface-web-m7.md) | Interface web M7, SPA REST et déploiement Nginx same-origin | Accepté — implémenté et validé techniquement ; validation utilisateur en attente |

## Format

Chaque ADR comporte :

- contexte ;
- décision ;
- alternatives étudiées ;
- conséquences positives ;
- conséquences négatives ;
- points de vigilance ;
- statut ;
- références.
