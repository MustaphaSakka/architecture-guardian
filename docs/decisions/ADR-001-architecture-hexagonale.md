# ADR-001 — Architecture hexagonale et DDD pragmatique

- **Statut :** Accepté
- **Date :** 2026-11-29
- **Portée :** architecture logicielle globale
- **Décideurs :** équipe Architecture Guardian

> **Amendement M7 (2026-12-03) :** l'interface web Vue.js est un **client externe** de
> l'API REST. Elle ne constitue pas une couche du cœur hexagonal Python et ne doit
> contenir aucune logique métier. Voir ADR-013.

---

## Contexte

Architecture Guardian doit combiner :

- un domaine métier stable (modèle C4, règles, analyses, rapports) ;
- plusieurs interfaces (REST, MCP, CLI) ;
- plusieurs adaptateurs techniques (Structurizr, YAML, OpenCode Go, reporting) ;
- des tests unitaires sans dépendance externe.

Une architecture centrée sur FastAPI ou sur l'outil Structurizr rendrait le domaine difficile à tester et à faire évoluer. L'objectif est de pouvoir remplacer un adaptateur sans toucher aux règles métier.

## Décision

Adopter une architecture hexagonale avec un DDD pragmatique :

- **Domain** : modèle C4, value objects, règles, résultats, analyse, rapport. Dépend uniquement de la bibliothèque standard Python.
- **Application** : cas d'utilisation, ports (`Protocol`), orchestration, politiques. Dépend du domaine.
- **Infrastructure** : adaptateurs Structurizr, YAML, OpenCode Go, reporting, configuration, logging. Implémente les ports.
- **Interfaces** : REST, MCP, CLI. Valident les entrées, appellent les cas d'utilisation et mappent les sorties.
- **Bootstrap** : composition root, seul endroit qui instancie les adaptateurs concrets.

Règles de dépendance :

```text
interfaces → application → domain
                  ▲
                  │ implémente
            infrastructure
```

Le domaine utilise des dataclasses, enums et `Protocol`. Pydantic est réservé aux frontières (API, MCP, YAML, réponse IA, configuration).

## Alternatives étudiées

| Alternative | Raison du rejet |
|---|---|
| Architecture en couches classique | Couplage plus fort entre métier et frameworks |
| Architecture centrée FastAPI | Domaine dépendant du framework, tests plus lourds |
| DDD tactique complet (agrégats, repositories, domain events) | Sur-ingénierie pour un POC |
| Architecture par fonctionnalités sans couches | Risque de duplication de logique entre REST, MCP et CLI |

## Conséquences positives

- Domaine testable sans Structurizr, OpenCode Go ou FastAPI.
- Interfaces interchangeables et cohérentes.
- Adaptateurs remplaçables (par exemple pour Architecture Drift).
- Séparation claire des responsabilités.
- Meilleure lisibilité pour un architecte senior.

## Conséquences négatives

- Plus de fichiers et de mappings DTO ↔ domaine.
- Nécessite de la discipline pour ne pas laisser fuiter des types techniques.
- Le composition root doit être maintenu explicitement.

## Points de vigilance

- Ne jamais importer FastAPI, Structurizr, OpenCode Go, SDK IA, client HTTP ou MCP dans `domain/`.
- Ne jamais appeler un adaptateur concret depuis un cas d'utilisation.
- Ne pas créer d'abstraction sans besoin réel.
- Les erreurs d'infrastructure doivent être traduites en erreurs applicatives explicites.

## Références

- [Architecture cible](../architecture/architecture.md)
- [CLAUDE.md](../../CLAUDE.md)
