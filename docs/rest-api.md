# API REST — M6 (consommée par l'interface web M7)

> **Statut :** implémentée et testée au M6. Les endpoints réutilisent les use cases
> `LoadArchitecture`, `EvaluateArchitecture` et `AnalyzeArchitecture`. Aucune logique
> métier n'est dupliquée dans les routes.

---

## 1. Base et endpoints

Base : `http://127.0.0.1:8000`

| Méthode | Chemin | Rôle |
|---|---|---|
| POST | `/api/v1/architectures/load` | Charger et valider un workspace Structurizr |
| POST | `/api/v1/architectures/evaluate` | Exécuter M3 et le Quality Gate |
| POST | `/api/v1/architectures/analyze` | Exécuter M3 puis M4 optionnel |
| GET | `/health` | Health check canonique |
| GET | `/api/v1/health` | Alias du contrat M0 |

`/compare`, `/rules` et l'authentification ne sont pas implémentés en M6.

---

## 2. Requêtes

`workspace_path` est un chemin **logique relatif** à `GUARDIAN_WORKSPACE_ROOT`
(`architecture/` par défaut). Les chemins absolus, la traversée `..`, les extensions
autres que `.dsl` et les fichiers hors racine sont refusés par le résolveur M2.

### Chargement

```json
{
  "workspace_path": "workspace.dsl"
}
```

### Évaluation

```json
{
  "workspace_path": "workspace.dsl"
}
```

### Analyse

```json
{
  "workspace_path": "workspace.dsl",
  "enable_ai": false
}
```

- `enable_ai=false` désactive M4 pour cet appel.
- `enable_ai=true` ne peut pas activer l'IA si la configuration globale la désactive.
- `enable_ai=null` ou absent utilise la configuration globale.

---

## 3. Réponses

- `?format=json` (défaut) : rapport JSON structuré, `application/json`.
- `?format=markdown` : rapport lisible, `text/markdown`.

Le contrat JSON est décrit dans [reporting.md](reporting.md). Il contient
`schema_version`, `analysis_type`, les métadonnées, l'architecture, la section M3
`deterministic_validation` et/ou la section M4 `ai_analysis`.

Depuis `schema_version` 1.1, `architecture` expose aussi `elements[]` et
`relationships[]`, triés par identifiant. Cette évolution est additive : les
champs et compteurs existants restent inchangés.

**Un Quality Gate `FAIL` est un résultat métier et reste en HTTP 200.** De même, une
analyse M4 `SKIPPED` ou `FAILED` reste en HTTP 200 et apparaît dans `ai_analysis`.

### Exemples PowerShell

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/api/v1/architectures/load `
  -ContentType application/json `
  -Body '{"workspace_path":"workspace.dsl"}'
```

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/api/v1/architectures/evaluate `
  -ContentType application/json `
  -Body '{"workspace_path":"workspace.dsl"}'
```

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/api/v1/architectures/analyze `
  -ContentType application/json `
  -Body '{"workspace_path":"workspace.dsl","enable_ai":false}'
```

### Exemple curl (Git Bash)

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/architectures/evaluate \
  -H "Content-Type: application/json" \
  -d '{"workspace_path":"workspace.dsl"}'
```

Sous PowerShell, préférer les exemples `Invoke-RestMethod` ci-dessus : le passage de
JSON entre guillemets à `curl.exe` y est fragile.

Pour Markdown :

```powershell
Invoke-WebRequest -Method Post `
  -Uri "http://127.0.0.1:8000/api/v1/architectures/analyze?format=markdown" `
  -ContentType application/json `
  -Body '{"workspace_path":"workspace.dsl","enable_ai":false}'
```

---

## 4. Codes HTTP

| Situation | HTTP | `code` |
|---|---|---|
| Succès, y compris Gate `FAIL` | `200` | — |
| Corps ou requête invalide | `422` | `REQUEST_VALIDATION_FAILED` |
| Extension non `.dsl` | `422` | `WORKSPACE_EXTENSION_NOT_ALLOWED` |
| DSL invalide | `422` | `DSL_VALIDATION_FAILED` |
| Workspace introuvable | `404` | `WORKSPACE_NOT_FOUND` |
| Chemin absolu, traversée ou hors racine | `403` | `WORKSPACE_PATH_NOT_ALLOWED` |
| Corps ou workspace trop volumineux | `413` | `WORKSPACE_TOO_LARGE` / `REQUEST_TOO_LARGE` |
| Java, WAR ou Structurizr indisponible | `503` | `JAVA_NOT_FOUND`, `STRUCTURIZR_*` |
| Catalogue de règles invalide, invariant ou erreur interne | `500` | `RULE_CATALOG_*`, `INTERNAL_ERROR` |

Les erreurs utilisent `application/problem+json` :

```json
{
  "type": "https://architecture-guardian/errors/workspace-not-found",
  "title": "Not Found",
  "status": 404,
  "detail": "Workspace file was not found.",
  "instance": "/api/v1/architectures/load",
  "code": "WORKSPACE_NOT_FOUND",
  "errors": null
}
```

Aucun chemin absolu, stderr Structurizr, secret ou trace interne n'est exposé.

---

## 5. OpenAPI

FastAPI expose :

- `/openapi.json`
- `/docs`
- `/redoc`

Les schémas de requête, de réponse et d'erreur sont documentés. Le contrat JSON est
versionné par `schema_version`. Les schémas `ElementReport` et `RelationshipReport`
documentent les listes d'éléments et de relations ajoutées en 1.1.

---

## 6. Sécurité et déploiement

- Aucun upload de fichier, aucun DSL inline.
- Les chemins sont délégués au résolveur M2.
- Limite du corps de requête : `GUARDIAN_MAX_REQUEST_BODY_BYTES` (défaut 16384).
- Aucune authentification en M6/M7 : ne pas exposer l'API sur un réseau non maîtrisé.
- En local, Uvicorn écoute sur `127.0.0.1`.
- Dans Docker, Uvicorn écoute sur `0.0.0.0` dans le conteneur ; publier le port
  uniquement sur `127.0.0.1` côté hôte :

```powershell
docker run --rm -p 127.0.0.1:8000:8000 architecture-guardian:local
```

- L'interface web M7 consomme cette API via le proxy same-origin Nginx (`/api` et
  `/health`). Aucune CORS n'est nécessaire ; le navigateur ne voit jamais MCP.
- Le M7 n'ajoute aucun endpoint et ne restructure pas le contrat. Seule la version
  `schema_version` passe de 1.0 à 1.1, de façon additive (listes `elements` et
  `relationships`).

---

## 7. Limites M6

- Pas de comparaison (`/compare`).
- Pas de catalogue de règles REST (`/rules`).
- Pas d'authentification, de rôles ni de rate limiting applicatif.
- Pas de persistance des rapports.
- Le format lisible est Markdown ; le HTML est différé.
