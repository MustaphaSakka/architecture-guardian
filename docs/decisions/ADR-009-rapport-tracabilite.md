# ADR-009 — Rapport JSON canonique et HTML dérivé

- **Statut :** Accepté — amendé par ADR-012 pour le M6, puis complété par l'amendement M7
- **Date :** 2026-11-29 (amendement M6 : 2026-12-02 ; amendement M7 : 2026-12-03)
- **Portée :** reporting et traçabilité
- **Décideurs :** équipe Architecture Guardian

> **Amendement M6 (ADR-012) :** le format lisible livré au M6 est **Markdown**, et non
> HTML. Le JSON reste le format canonique et versionné par `schema_version`. Le HTML
> dérivé reste une évolution possible, mais n'est pas implémenté en M6. Les sections
> M3 et M4 restent strictement séparées.

> **Amendement M7 (2026-12-03) :** le contrat JSON livré est `schema_version` **1.1**.
> Il diffère de la structure initialement envisagée ci-dessous : il ne contient ni
> `report_id`, ni `report hash`, ni section `comparison`, ni sections séparées
> `recommendations` / `synthesis` / `metadata`. Le rapport réel contient
> `schema_version`, `generated_at`, `application`, `analysis_type`, `architecture`
> (identité, `source_path`, compteurs, vues, éléments et relations), `structurizr_version`,
> `mapping_diagnostics`, `deterministic_validation` et `ai_analysis`. Aucune persistance
> n'existe. Le HTML dérivé reste non implémenté.

---

## Contexte

Le rapport doit permettre à un architecte de comprendre rapidement :

- les problèmes prioritaires ;
- les violations déterministes ;
- les observations et inférences de l'IA ;
- les recommandations ;
- les informations manquantes.

Il doit aussi être exploitable par la CI et par des outils, sans ambiguïté entre ce qui est prouvé et ce qui est suggéré.

## Décision

Produire deux formats :

1. **JSON canonique**, versionné par `schema_version`, destiné à la CI, aux outils et à l'archivage.
2. **HTML dérivé**, lisible par un architecte, autonome, auto-échappé et sans ressource externe.

### Structure du rapport

1. `schema_version`
2. `report_id`
3. `generated_at`
4. `application`
5. `architecture` : nom, description, hash, éléments, relations, vues
6. `structurizr_validation`
7. `deterministic_validation` : résultats, synthèse, quality policy
8. `ai_analysis` : statut, modèle, analyse, grounding warnings
9. `comparison` : optionnel
10. `recommendations`
11. `synthesis`
12. `metadata` : versions, durée, `analysis_id`

### Règles

- Les résultats déterministes et l'analyse IA sont dans des sections distinctes.
- Chaque finding IA porte sa source (`MODEL_OBSERVATION` ou `AI_INFERENCE`).
- Les références non ancrées sont signalées.
- Les recommandations sont séparées des constats.
- Aucun secret, aucune clé, aucun chemin absolu.
- Le HTML est dérivé du JSON et ne contient pas de logique métier.
- Le rapport contient les versions de l'outil, des règles et du modèle IA pour la traçabilité.

## Alternatives étudiées

| Alternative | Raison du rejet |
|---|---|
| HTML uniquement | Non exploitable par la CI et les outils |
| JSON uniquement | Moins lisible pour un architecte |
| Rapport narratif IA uniquement | Non déterministe, non auditable |
| Base de données de rapports | Hors MVP |
| PDF généré | Complexité et rendu moins testable |

## Conséquences positives

- Un format stable pour la CI et les outils.
- Un format lisible pour l'architecte.
- Séparation explicite des preuves et des inférences.
- Traçabilité des analyses.
- Possibilité de comparer des rapports dans le temps.

## Conséquences négatives

- Deux formats à maintenir.
- Un template HTML à tester.
- Un schéma JSON à versionner.

## Points de vigilance

- Ne jamais inclure de secret ou de chemin absolu.
- Ne jamais fusionner les sections déterministe et IA.
- Maintenir la compatibilité du schéma ou changer `schema_version`.
- Tester l'échappement HTML.
- Ne pas générer de HTML à partir de contenu non échappé.

## Références

- [Spécification MVP](../specifications/mvp.md)
- [Architecture cible](../architecture/architecture.md)
