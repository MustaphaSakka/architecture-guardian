# ADR-012 — Interfaces REST, CLI et reporting JSON/Markdown du M6

- **Statut :** Accepté — implémenté au M6 ; amendé au M7 (schema 1.1, interface web)
- **Date :** 2026-12-02 (amendement M7 : 2026-12-03)
- **Portée :** API REST, CLI, reporting et contrats de sortie
- **Décideurs :** équipe Architecture Guardian

> **Amendement M7 (2026-12-03) :** le contrat public passe de `schema_version` 1.0 à
> **1.1** de façon additive, pour exposer `architecture.elements[]` et
> `architecture.relationships[]` nécessaires à l'interface web. Aucun champ 1.0 n'est
> renommé, supprimé ou modifié ; les sections M3/M4 et le rendu Markdown sont inchangés.
> La décision de fond ci-dessous reste applicable.

---

## Contexte

Les Milestones 1 à 5 ont livré le socle technique, le chargement Structurizr, le moteur de
règles M3, l'analyse qualitative M4 et un serveur MCP stdio. Le M6 doit exposer les mêmes
cas d'utilisation via REST et CLI, et produire des rapports exploitables.

Contraintes :

- aucune duplication de logique métier dans les contrôleurs REST ou la CLI ;
- M3 reste autoritaire pour la conformité et le Quality Gate ;
- M4 reste consultative et ne modifie jamais M3 ;
- aucun second modèle métier pour les rapports ;
- aucune persistance, base de données ou historique en M6 ;
- aucune authentification ni upload de fichiers en M6 ;
- pas de comparaison d'architectures en M6 ;
- sécurité : chemins allowlistés, pas de chemin absolu, pas de secret.

L'ADR-009 prévoyait un rapport HTML dérivé. Le M6 retient finalement **Markdown** comme
format lisible, plus simple et sans dépendance de template.

## Décision

### API REST

Endpoints sous `/api/v1/architectures` :

| Méthode | Chemin | Use case(s) |
|---|---|---|
| POST | `/load` | `LoadArchitecture` |
| POST | `/evaluate` | `EvaluateArchitecture` |
| POST | `/analyze` | `EvaluateArchitecture` puis `AnalyzeArchitecture` |

- Le corps de requête contient `workspace_path`, un chemin logique relatif à
  `GUARDIAN_WORKSPACE_ROOT`.
- `analyze` accepte `enable_ai: bool | null` ; `false` désactive M4 pour l'appel.
- Le format de réponse est JSON par défaut, Markdown avec `?format=markdown`.
- Un Quality Gate `FAIL` est un résultat métier et reste en **HTTP 200**.
- Une erreur M4 reste dans `ai_analysis` et ne produit pas d'erreur HTTP.
- Les erreurs utilisent `application/problem+json`, avec un champ `code` stable.
- Aucun upload, aucun DSL inline, aucune écriture de fichier.

### CLI

Commande `architecture-guardian`, construite avec `argparse` de la bibliothèque standard :

```text
architecture-guardian load workspace.dsl
architecture-guardian evaluate workspace.dsl
architecture-guardian analyze workspace.dsl
architecture-guardian analyze workspace.dsl --no-ai
```

- `--format markdown|json`, Markdown par défaut.
- Rapport sur `stdout`, logs sur `stderr`.
- Pas d'option `--output` : la redirection shell suffit et évite d'ajouter une écriture
  de fichiers non nécessaire.
- Codes de sortie : `0` succès/PASS, `1` Gate FAIL, `2` usage/validation, `3` erreur
  technique.
- Une erreur ou un skip M4 ne change pas le code de sortie ; M4 est consultative.

### Reporting

- `ReportDocument` est une enveloppe immuable qui référence `LoadedArchitecture`,
  `EvaluationReport` et `ArchitectureAnalysisReport` existants. Ce n'est pas un second
  modèle métier.
- `ReportBuilder` construit le document sans recharger ni recalculer.
- `ReportService` sélectionne un `ReportRenderer` injecté.
- `JsonReportRenderer` produit le contrat public `schema_version: "1.0"` au M6, puis
  `"1.1"` depuis le M7 (voir l'amendement en tête d'ADR).
- `MarkdownReportRenderer` produit un rapport lisible, échappé contre l'injection
  Markdown/HTML.
- Aucun chemin absolu, secret, prompt IA ou réponse brute dans les rapports.
- Les sections M3 (`deterministic_validation`) et M4 (`ai_analysis`) sont toujours
  distinctes ; `analysis_type` vaut `load`, `evaluate` ou `analyze`.

### Sécurité et déploiement

- Les chemins sont délégués au résolveur M2 ; REST et CLI ne réimplémentent pas la
  sécurité des chemins.
- Limite de taille du corps REST configurable (`GUARDIAN_MAX_REQUEST_BODY_BYTES`,
  défaut 16384 octets).
- En local, le serveur écoute sur `127.0.0.1` par défaut.
- Dans Docker, Uvicorn écoute sur `0.0.0.0` à l'intérieur du conteneur ; le port est
  publié uniquement sur `127.0.0.1` côté hôte.
- Aucune authentification en M6 : l'API ne doit pas être exposée sur un réseau non
  maîtrisé.

## Alternatives étudiées

| Alternative | Raison du rejet |
|---|---|
| Typer/Click pour la CLI | Dépendance supplémentaire sans besoin fonctionnel pour trois commandes |
| Rapport HTML/Jinja2 | Dépendance et template supplémentaires ; Markdown suffit en M6 |
| Réutiliser les schémas MCP comme contrat REST | Couplage REST/MCP et contrat moins adapté au reporting |
| Dupliquer les payloads dans REST et CLI | Risque de divergence et violation de la réutilisation |
| Persister les rapports | Hors périmètre M6, complexité et surface de sécurité |
| Authentification en M6 | Aucun besoin identifié ; à traiter avant exposition réseau |
| `/validate`, `/compare`, `/rules` dès M6 | Périmètre M6 limité à load/evaluate/analyze ; comparaison différée |

## Conséquences positives

- Contrat REST et CLI unique, fondé sur les mêmes use cases et le même reporting.
- Aucune logique métier dupliquée.
- M3 et M4 restent strictement séparés et traçables.
- Aucune dépendance runtime supplémentaire.
- Rapports JSON stables et Markdown lisibles, sans HTML non maîtrisé.
- Sécurité des chemins réutilisée sans réimplémentation.

## Conséquences négatives

- Le schéma JSON doit être maintenu et versionné.
- Le rendu Markdown doit rester aligné sur les modèles de domaine.
- L'absence d'authentification interdit une exposition réseau non maîtrisée.
- Le HTML et la persistance restent des évolutions à traiter séparément.

## Points de vigilance

- Ne jamais recalculer M3 pour produire un rapport : réutiliser l'évaluation existante.
- Ne jamais laisser M4 modifier M3 ou le Quality Gate.
- Ne jamais exposer de chemin absolu, de secret ou de trace interne.
- Maintenir `schema_version` et les types du contrat JSON.
- Échapper les contenus non fiables dans Markdown.
- Toute nouvelle interface doit réutiliser les use cases existants.

## Références

- [ADR-001](ADR-001-architecture-hexagonale.md)
- [ADR-009](ADR-009-rapport-tracabilite.md)
- [Documentation REST](../rest-api.md)
- [Documentation CLI](../cli.md)
- [Documentation reporting](../reporting.md)
- [Architecture cible](../architecture/architecture.md)
