# ADR-016 — Diagnostic des réponses IA invalides

## Statut

Accepté.

## Contexte

Les échecs `AI_INVALID_RESPONSE` de M4 étaient indiscernables : le provider
rejetait les erreurs Pydantic et les violations du domaine derrière un message
générique, sans conserver `str(exc)`, les chemins de champs ni l’étape de
validation. Les expériences Langfuse ne permettaient pas de savoir si la réponse
était mal formée, non conforme au schéma ou invalide au sens du domaine.

## Décision

1. Distinguer les étapes `schema` et `domain` dans le provider OpenCode Go.
2. Capturer les erreurs Pydantic avec `errors(include_input=False)`, conserver
   `loc`, `type` et un message technique expurgé.
3. Capturer le message des `DomainValidationError`, l’expurger et le mapper vers
   des codes stables (`DOMAIN_EVIDENCE_M3_RULE_ID_REQUIRED`, etc.).
4. Ajouter un trailer JSON expurgé à `error_message` :
   `[diagnostic={"code": ..., "stage": ..., "fields": [...]}]`.
5. Journaliser des champs structurés : provider, modèle, étape, code, champs,
   détail expurgé, taille de réponse, `finish_reason`, `attempts`.
6. Propager les champs diagnostiques dans `CaseAnalysis` et `CaseResult` côté
   évaluation, sans modifier les contrats REST/MCP ni les modèles métier publics.
7. Ajouter une capture brute locale optionnelle, désactivée par défaut,
   réservée à `development`, limitée en taille, expurgée, stockée sous
   `reports/` et jamais transmise à Langfuse.

## Justification

- Le code métier reste `AI_INVALID_RESPONSE` pour la compatibilité.
- Aucun objet `AnalysisDiagnostic` n’est ajouté aux modèles métier publics.
- Les chemins de champs et invariants permettent un diagnostic exploitable sans
  exposer les valeurs d’entrée ni la réponse du modèle.
- La capture brute reste un outil de développement explicitement activé.

## Conséquences

- Le contenu de `error_message` gagne un trailer technique expurgé ; le schéma
  REST/MCP est inchangé.
- Les champs diagnostiques sont visibles dans les résultats d’expérience
  Langfuse.
- Aucune réponse brute n’est conservée par défaut.
- Une erreur d’expurgation désactive la capture pour l’appel concerné.
