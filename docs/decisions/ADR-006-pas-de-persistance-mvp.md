# ADR-006 — Aucune persistance en base dans le MVP

- **Statut :** Accepté
- **Date :** 2026-11-29
- **Portée :** stockage et historique
- **Décideurs :** équipe Architecture Guardian

---

## Contexte

Le MVP doit analyser un workspace, exécuter des règles et produire un rapport. Aucun besoin fonctionnel de requêtage historique, de multi-tenant ou de reprise après incident n'est démontré.

Ajouter une base de données introduirait :

- une dépendance d'exploitation ;
- des migrations ;
- un modèle de données supplémentaire ;
- des tests et une configuration accrus ;
- un risque de sur-ingénierie.

## Décision

Le MVP est **stateless** :

- aucune base de données ;
- aucun ORM, aucune migration ;
- les rapports sont écrits dans un répertoire autorisé (`reports/`) ;
- le rapport JSON contient un `report_id`, un horodatage, un hash de workspace et les versions utiles à la traçabilité ;
- les réponses API et MCP sont calculées à la demande ;
- aucun historique n'est conservé par l'application.

Le cas d'utilisation de comparaison reçoit deux modèles chargés explicitement ; il ne dépend d'aucun stockage.

## Alternatives étudiées

| Alternative | Raison du rejet |
|---|---|
| SQLite local | Non requis ; ajoute un modèle et des migrations |
| PostgreSQL | Sur-dimensionné pour un POC mono-utilisateur |
| Stockage objet | Complexité d'exploitation sans besoin démontré |
| Cache mémoire persistant | Aucun besoin de reprise ou de partage d'état |
| Journal de fichiers comme base | Faux besoin de traçabilité ; le rapport suffit |

## Conséquences positives

- Déploiement simple.
- Tests simples et rapides.
- Aucun schéma de base à maintenir.
- API et MCP restent sans état.
- Respect de la consigne « SQLAlchemy uniquement si nécessaire ».

## Conséquences négatives

- Pas d'historique consultable.
- Pas de tendance ni de tableau de bord persistant.
- La traçabilité repose sur les fichiers de rapport et les artifacts CI.

## Points de vigilance

- Ne pas introduire SQLAlchemy sans besoin concret validé.
- Si un historique devient nécessaire, ajouter un port dédié et un ADR.
- Ne pas stocker de secrets dans les rapports.
- Ne pas utiliser le système de fichiers comme base de données implicite.

## Références

- [Spécification MVP](../specifications/mvp.md)
- [Roadmap](../roadmap.md)
