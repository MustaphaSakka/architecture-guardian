# ADR-013 — Interface web M7, SPA REST et déploiement Nginx same-origin

- **Statut :** Accepté — implémenté et validé techniquement au M7 ; validation utilisateur finale en attente
- **Date :** 2026-12-03
- **Portée :** interface de consultation et de pilotage, déploiement frontend
- **Décideurs :** équipe Architecture Guardian

---

## Contexte

Les Milestones 1 à 6 fournissent le chargement Structurizr, le moteur déterministe M3,
l'analyse qualitative M4, le serveur MCP stdio, l'API REST, la CLI et le reporting
JSON/Markdown. Le M7 doit fournir une interface web permettant à un architecte de suivre
le parcours complet : charger un workspace, explorer le modèle C4, consulter M3 et M4,
puis produire un rapport.

Contraintes :

- aucune duplication de règle métier dans le navigateur ;
- M3 reste autoritaire pour la conformité et le Quality Gate ;
- M4 reste consultative et ne modifie jamais M3 ;
- aucune persistance ni historique dans le MVP ;
- aucune authentification ni gestion multi-utilisateur à ce stade ;
- aucun secret ni chemin absolu exposé au navigateur ;
- même socle applicatif, sans second backend ;
- les M1 à M6 ne doivent pas être refondus pour le frontend.

## Décision

### Application

- **Vue.js 3 + TypeScript strict**, construite avec **Vite**.
- **Pinia** pour l'état de session, **Vue Router** pour la navigation, **Tailwind CSS 4**
  pour la présentation.
- Client HTTP : `fetch` natif, avec types générés depuis l'OpenAPI du backend.
- Tests : **Vitest**, **Vue Test Utils**, **axe-core**.

### Périmètre fonctionnel

- Dashboard : état du backend, parcours guidé, résumés de session.
- Architecture : chargement d'un workspace logique et exploration des éléments,
  relations, vues et diagnostics.
- Évaluation M3 : statut global, Quality Gate, résultats et findings.
- Analyse M4 : synthèse, risques, recommandations, observations, hypothèses,
  informations manquantes et avertissements de grounding.
- Rapport : restitution consolidée et export JSON/Markdown.
- Page introuvable et états d'erreur REST.

### Séparation des responsabilités

- Le frontend consomme **uniquement l'API REST M6** :
  `/api/v1/architectures/load`, `/evaluate`, `/analyze` et `/health`.
- Il ne contient aucune règle, aucun calcul de statut global, aucun Quality Gate et aucune
  transformation métier du rapport.
- M3 et M4 sont affichés dans des sections distinctes. Une analyse M4 `SKIPPED`, `FAILED`
  ou `REFUSED` est un résultat partiel, jamais un faux succès.
- Les liens C4 utilisent les identifiants réels renvoyés par le backend ; aucune
  correspondance n'est inventée.

### État de session

- L'état Pinia est **en mémoire uniquement** : aucun stockage navigateur, aucune
  persistance serveur.
- Un rechargement de page réinitialise la session.
- Un nouveau chargement invalide l'évaluation et l'analyse précédentes.
- Le mode IA demandé est conservé pour un export fidèle ; l'export `/analyze` relance
  l'opération côté backend et peut donc produire une analyse différente.

### Export des rapports

- Le **Markdown et le JSON sont produits par le backend**, jamais reconstruits dans Vue.
- L'export appelle explicitement `load`, `evaluate` ou `analyze` avec `?format=json` ou
  `?format=markdown`.
- Une réponse `application/problem+json` reste une erreur et n'est jamais proposée comme
  fichier de rapport.
- Le nom de fichier proposé est assaini ; aucun chemin absolu n'est exposé.

### Déploiement

- Build de production Vite, servi par **Nginx 1.27** dans une image multi-stage
  (`node:24-alpine` → `nginx:1.27-alpine`).
- Service `web` dans `docker-compose.yml`, dépendant du healthcheck du service `api`.
- **Same-origin** : Nginx sert la SPA et proxyfie `/api` et `/health` vers `api:8000`.
  Aucune CORS n'est nécessaire.
- Fallback SPA vers `index.html` ; `proxy_read_timeout` porté à 330 s pour M4.
- En-têtes `X-Content-Type-Options`, `X-Frame-Options` et `Referrer-Policy`.
- Ports publiés uniquement sur `127.0.0.1` côté hôte (`8000` pour l'API, `8080` pour le web).

### Contrat REST

- Le M7 introduit `schema_version` **1.1**, évolution additive : `architecture.elements[]`
  et `architecture.relationships[]`, triés par identifiant.
- Aucun champ existant du contrat 1.0 n'est renommé, supprimé ou modifié.
- Le rendu Markdown et les sections M3/M4 restent inchangés.

## Alternatives étudiées

| Alternative | Raison du rejet |
|---|---|
| Rendu serveur (Jinja2/HTML) | Second modèle de présentation, moins interactif pour l'exploration C4 |
| Servir la SPA directement par FastAPI | Mélange des responsabilités et configuration statique moins adaptée |
| Second backend dédié au frontend | Duplication et complexité sans besoin démontré |
| Recalculer les statuts ou le rapport dans Vue | Violation de M3 autoritaire et risque de divergence |
| Persistance locale (`localStorage`) | Aurait simulé un historique inexistant |
| CORS avec une origine séparée | Complexité et surface de sécurité inutiles pour un usage local |
| Rendu Markdown côté client | Divergence avec le rendu backend et risque d'injection |

## Conséquences positives

- Une seule logique métier : REST, MCP, CLI et web partagent les mêmes cas d'utilisation.
- Aucun couplage du frontend aux types du domaine Python.
- M3 et M4 restent visuellement et fonctionnellement séparés.
- Aucune CORS et aucun secret dans le bundle : les seules variables `VITE_*` sont publiques.
- Les exports restent strictement conformes au contrat backend.
- Déploiement reproductible avec Docker Compose.

## Conséquences négatives

- Le frontend doit maintenir ses propres types et transformations de présentation.
- Un export M4 relance l'analyse et peut varier entre deux appels.
- Sans persistance, un rechargement de page perd le parcours.
- L'absence d'authentification interdit une exposition réseau non maîtrisée.
- La validation utilisateur et l'audit RGAA manuel restent à faire.

## Points de vigilance

- Ne jamais recalculer une règle, un statut ou un Quality Gate dans Vue.
- Ne jamais présenter une analyse M4 comme un résultat M3.
- Ne jamais stocker de secret dans une variable `VITE_*` ni dans le navigateur.
- Ne jamais générer le Markdown côté client.
- Maintenir la compatibilité du contrat `schema_version` 1.1.
- Vérifier les contrastes, le zoom/reflow et les lecteurs d'écran au-delà d'axe-core.
- Attendre la validation utilisateur avant de démarrer le M8.

## Références

- [ADR-001](ADR-001-architecture-hexagonale.md)
- [ADR-003](ADR-003-regles-deterministes-ia-consultative.md)
- [ADR-012](ADR-012-interfaces-rest-cli-reporting.md)
- [Documentation de l'interface web](../frontend.md)
- [Documentation REST](../rest-api.md)
- [Documentation reporting](../reporting.md)
