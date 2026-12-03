# CLI — M6

> **Statut :** implémentée et testée au M6. La CLI utilise `argparse` de la bibliothèque
> standard et réutilise les trois use cases existants. Aucune logique métier n'est
> dupliquée.

---

## 1. Commande

Entry point installé par `uv sync` :

```powershell
architecture-guardian --version
architecture-guardian --help
```

Le module équivalent pour l'intégration et les tests est :

```powershell
uv run python -m architecture_guardian.bootstrap.cli --help
```

`workspace_path` est relatif à `GUARDIAN_WORKSPACE_ROOT` (`architecture/` par défaut),
comme pour les scripts et le serveur MCP.

---

## 2. Commandes

```powershell
architecture-guardian load workspace.dsl
architecture-guardian evaluate workspace.dsl
architecture-guardian analyze workspace.dsl
architecture-guardian analyze workspace.dsl --no-ai
```

| Commande | Use cases | Résultat |
|---|---|---|
| `load` | `LoadArchitecture` | Résumé C4, vues, diagnostics, version Structurizr |
| `evaluate` | `EvaluateArchitecture` | M3, findings, Quality Gate |
| `analyze` | `EvaluateArchitecture` puis `AnalyzeArchitecture` | M3 + M4, séparés |
| `analyze --no-ai` | `EvaluateArchitecture` + M4 désactivé | M3 + M4 `SKIPPED` / `AI_DISABLED` |

`analyze` évalue M3 **une seule fois** et transmet ce rapport existant à M4. M4 ne
modifie jamais `EvaluationReport`, les findings ni le Quality Gate.

---

## 3. Formats

```powershell
architecture-guardian evaluate workspace.dsl --format markdown   # défaut
architecture-guardian evaluate workspace.dsl --format json
```

- Markdown : rapport lisible pour un développeur ou un architecte.
- JSON : contrat stable et versionné, adapté à la CI et aux outils.

Le rapport est écrit sur `stdout`. Les logs restent sur `stderr`. La CLI n'écrit aucun
fichier ; utiliser la redirection shell :

```powershell
architecture-guardian evaluate workspace.dsl --format json > report.json
```

---

## 4. Codes de sortie

| Code | Signification |
|---|---|
| `0` | Succès ; Quality Gate `PASS` (ou `load` réussi) |
| `1` | Succès ; Quality Gate `FAIL` |
| `2` | Erreur d'usage ou de validation : argument invalide, workspace introuvable, chemin refusé, DSL invalide |
| `3` | Erreur technique : Java/WAR, Structurizr, export, catalogue de règles, invariant ou erreur inattendue |

Un Gate `FAIL` n'est **pas** une erreur technique : il produit `1`, pas `3`.

Une erreur ou un skip M4 ne change pas le code de sortie : M4 est consultative. Le
statut et le code d'erreur restent visibles dans la section `ai_analysis` du rapport.

---

## 5. Exemples

```powershell
# Rapport Markdown par défaut
uv run architecture-guardian load workspace.dsl

# Rapport JSON pour la CI
uv run architecture-guardian evaluate workspace.dsl --format json

# Analyse M3 + M4 selon la configuration globale
uv run architecture-guardian analyze workspace.dsl

# Analyse avec M4 désactivé
uv run architecture-guardian analyze workspace.dsl --no-ai

# Exemple non conforme : Gate FAIL, code de sortie 1
uv run architecture-guardian evaluate examples/interventions-non-compliant.dsl --format json
```

Pour une analyse live OpenCode Go, la configuration `GUARDIAN_AI_ENABLED` et
`OPENCODE_API_KEY` s'applique comme pour les scripts et le serveur MCP. Ne jamais
committer la clé.

---

## 6. Docker

Le entry point est installé dans l'image applicative (tag libre, par exemple
`architecture-guardian:local`) :

```powershell
docker run --rm architecture-guardian:local architecture-guardian load workspace.dsl
docker run --rm architecture-guardian:local architecture-guardian evaluate workspace.dsl --format json
docker run --rm architecture-guardian:local architecture-guardian analyze workspace.dsl --no-ai
```

Pour le serveur REST :

```powershell
docker run --rm -p 127.0.0.1:8000:8000 architecture-guardian:local
```

---

## 7. Limites M6

- `--output` n'est pas proposé : utiliser la redirection stdout.
- Pas de mode `--strict-ai` : une erreur M4 ne change pas le code de sortie.
- Pas d'authentification ni de configuration distante.
- Pas de comparaison ni de persistance.
