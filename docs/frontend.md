# Interface web — M7

> **Statut :** interface Vue.js 3 réalisée et validée techniquement au M7. La **validation
> utilisateur finale reste à effectuer**. Les fonctionnalités backend M1–M6 sont
> inchangées ; le contrat REST gagne seulement `schema_version` 1.1, de façon additive.
>
> **Décision d'architecture :** [ADR-013](decisions/ADR-013-interface-web-m7.md) —
> interface SPA consommant REST, état de session non persisté, export généré par le
> backend et déploiement Nginx same-origin.

## 0. Fonctionnalités et statut réel

| Fonctionnalité | Statut |
|---|---|
| Dashboard et parcours guidé | **Implémenté et testé** |
| Chargement et exploration C4 | **Implémenté et testé** |
| Évaluation M3 et Quality Gate | **Implémenté et testé** |
| Analyse M4 consultative | **Implémenté et testé** (mock et désactivé) |
| Rapport consolidé et export JSON/Markdown | **Implémenté et testé** |
| Déploiement Nginx same-origin | **Implémenté et testé** |
| Analyse OpenCode Go live | **Non validé** : dépend d'une clé et d'un test live |
| Authentification, comptes, rôles | **Non implémenté** |
| Persistance, historique, comparaison | **Non implémenté** |
| Audit RGAA manuel complet | **À faire** |

---

## 1. Stack et organisation

- Vue.js 3, TypeScript strict, Vite.
- Vue Router, Pinia.
- Tailwind CSS v4, composants natifs accessibles.
- Fetch API natif, types générés depuis l'OpenAPI du backend.
- Vitest, Vue Test Utils, axe-core.

```text
frontend/
├── src/app/                  # application, router
├── src/components/
│   ├── layout/               # shell, navigation, santé backend
│   ├── common/               # badges, alertes, états, liens C4
│   ├── architecture/         # chargement, explorateur C4
│   ├── evaluation/           # résultats M3, règles, preuves
│   ├── analysis/             # synthèse et résultats M4
│   └── reporting/            # rapport consolidé et export
├── src/composables/          # charger, évaluer, analyser
├── src/features/             # transformations de présentation et filtres
├── src/services/api/         # client REST
├── src/services/reporting/   # export JSON/Markdown
├── src/stores/               # session Pinia
├── src/types/                # types OpenAPI générés
├── src/views/                # Dashboard, Architecture, M3, M4, Rapport
└── tests/                    # unitaires, composants, vues, a11y
```

## 2. Routes

| Route | Écran |
|---|---|
| `/` | Tableau de bord |
| `/architecture` | Chargement et exploration C4 |
| `/evaluation` | Évaluation déterministe M3 |
| `/analysis` | Analyse qualitative M4 |
| `/report` | Rapport consolidé et export |
| `/:pathMatch(.*)*` | Page introuvable |

## 3. État de session

Le store Pinia ne persiste rien :

- `architecture` : dernier chargement réussi ;
- `evaluation` : dernier rapport M3, y compris le M3 renvoyé par `/analyze` ;
- `analysis` : dernier rapport M4 ;
- `analysisRequestedAi` : mode IA demandé pour ce rapport, utilisé pour un export fidèle ;
- `analysisRequestedAi` est remis à `null` lors d'un nouveau chargement ou d'une nouvelle évaluation M3.

Un nouveau chargement réussi invalide M3 et M4. Une erreur HTTP M4 conserve les rapports
précédents. Un rapport M4 `SKIPPED`, `FAILED` ou `REFUSED` reste un résultat HTTP valide :
il est affiché comme tel, sans masquer M3.

## 4. Navigation C4

Les résultats M3 et M4 référencent les éléments par identifiant réel. Les liens utilisent
`/architecture?element=<id>` ; l'explorateur ouvre le détail correspondant. Un identifiant
absent est affiché neutralement (`id (élément non chargé)`), sans correspondance inventée.

## 5. Reporting

`/report` restitue les données de la session :

- architecture, compteurs et vues ;
- Quality Gate et statuts M3 ;
- résultats détaillés des règles M3 ;
- synthèse M4, risques, recommandations, observations, hypothèses et informations manquantes ;
- état « complet » ou « partiel » explicite.

Aucun rapport n'est stocké côté serveur. L'export appelle explicitement l'endpoint
`load`, `evaluate` ou `analyze` avec `?format=json` ou `?format=markdown` :

- le Markdown est produit par le backend, jamais reconstruit dans Vue ;
- le JSON conserve le contrat `schema_version` 1.1 ;
- la réponse `application/problem+json` reste une erreur, jamais un fichier Markdown ;
- le nom de fichier du serveur est utilisé s'il est fourni ; sinon un nom sûr est généré ;
- la génération d'un export relance l'opération côté backend. Pour `/analyze`, le mode IA
  enregistré dans la session est réutilisé ; une analyse M4 peut varier entre deux appels.

## 6. Développement

Backend M6 sur `127.0.0.1:8000`, puis :

```powershell
cd frontend
npm install
npm run dev
```

Vite sert l'application sur `http://127.0.0.1:5173` et proxyfie `/api` et `/health` vers
`http://127.0.0.1:8000`. Aucune CORS n'est nécessaire.

`VITE_API_BASE_URL` est vide par défaut (même origine). Il ne doit jamais contenir de
secret : seules des valeurs publiques `VITE_*` sont exposées au navigateur.

## 7. Qualité et tests

```powershell
cd frontend
npm run typecheck
npm run lint
npm run format:check
npm test
npm run build
```

Les tests d'accessibilité ciblés utilisent axe-core. Le contraste et la mise en page
doivent être vérifiés manuellement, axe-core sous jsdom ne les mesure pas.

## 8. Docker / Nginx

Le service `web` de `docker-compose.yml` construit le frontend, le sert avec Nginx et
proxyfie `/api` et `/health` vers le service `api` :

```powershell
docker compose up --build
# Interface : http://127.0.0.1:8080
# API :       http://127.0.0.1:8000
```

- même origine : pas de CORS ;
- port web publié uniquement sur `127.0.0.1` ;
- fallback SPA vers `index.html` ;
- `proxy_read_timeout` porté à 330 s pour l'analyse M4 ;
- en-têtes `X-Content-Type-Options`, `X-Frame-Options` et `Referrer-Policy` ;
- l'image backend et le service `api` ne sont pas modifiés par le frontend.

Validation ciblée réalisée avec une image backend construite depuis le code courant :

- health et proxy `/health` : OK ;
- `/` et `/report` : SPA 200 `text/html` ;
- `load` via Nginx : `schema_version` 1.1, 22 éléments, 20 relations ;
- `evaluate` via Nginx : Quality Gate PASS, 7 règles ;
- `analyze` mock via Nginx : Markdown `text/markdown`, statut M4 `COMPLETED` ;
- workspace absent : 404 `application/problem+json` transmis sans altération.

## 9. Validation M7

- `vue-tsc --noEmit` : OK.
- ESLint : OK.
- Prettier `--check` : OK.
- Vitest complet : 54 fichiers, 244 tests réussis (vérifié le 03/12/2026).
- Build Vite de production : OK.
- Image web Nginx : construite et validée.
- axe-core : tests ciblés sur le dashboard, l'explorateur C4, M3, M4 et le rapport.

Vérifications manuelles restant à effectuer pour une revendication RGAA complète :
contrastes réels, zoom/reflow jusqu'à 320 px, lecteur d'écran (NVDA/VoiceOver) et rendu
visuel mobile/tablette.

## 10. Limites

- Pas d'authentification, de comptes ni de rôles.
- Pas de persistance : un rechargement de page réinitialise la session.
- Pas d'historique de rapports ni de comparaison.
- Le rapport Markdown est affiché brut ou téléchargé ; il n'est pas rendu en HTML.
- La catégorie des règles M3 n'est pas exposée par le contrat ; le filtre correspondant
  n'est pas proposé.
- Un rapport M4 non abouti est présenté comme partiel, jamais comme complet.
- Le test live OpenCode Go reste dépendant d'une clé absente ; le provider mock est la
  référence reproductible.
