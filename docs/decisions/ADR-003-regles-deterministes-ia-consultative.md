# ADR-003 — Règles déterministes et IA consultative

- **Statut :** Accepté
- **Date :** 2026-11-29
- **Portée :** moteur de conformité et analyse IA
- **Décideurs :** équipe Architecture Guardian

---

## Contexte

Les contrôles de conformité architecturale doivent être :

- reproductibles ;
- auditables ;
- explicables ;
- indépendants d'un service externe ;
- capables de fonctionner en CI sans clé API.

Une analyse IA peut apporter une lecture qualitative, mais elle est probabiliste, non déterministe et peut produire des affirmations non fondées. Elle ne doit donc pas décider de la conformité.

## Décision

Séparer strictement deux moteurs :

1. **Moteur de règles déterministe**
   - règles externalisées en YAML ;
   - évaluateurs purs, sans I/O ;
   - statuts `PASS`, `FAIL`, `INCONCLUSIVE`, `NOT_APPLICABLE`, `ERROR` ;
   - sévérités `INFO`, `LOW`, `MEDIUM`, `HIGH`, `CRITICAL` ;
   - quality gate configurable ;
   - aucune dépendance à l'IA.

2. **Analyse IA consultative**
   - activée explicitement ;
   - produit des findings, recommandations et informations manquantes ;
   - séparée dans le rapport ;
   - ne modifie jamais un résultat de règle ;
   - ne bloque jamais la CI.

Le moteur de règles ne connaît pas le contenu métier des règles. Il orchestre des évaluateurs enregistrés par type. Ajouter une instance de règle existante ne nécessite que du YAML ; ajouter un nouveau type nécessite un évaluateur et son enregistrement, sans modification de l'orchestration.

### Mise en œuvre au M3

- Catalogue YAML validé strictement avec Pydantic.
- Registre `rule_type → évaluateur` dans l'infrastructure.
- Évaluateurs purs dans le domaine.
- `RuleEngine` isole chaque échec en résultat `ERROR`.
- `QualityGateEvaluator` applique une politique configurable.
- Relations Structurizr explicites, implicites et de déploiement classifiées explicitement.
- Aucun appel IA dans le chemin de conformité.

## Alternatives étudiées

| Alternative | Raison du rejet |
|---|---|
| IA seule pour la conformité | Non déterministe, non auditable, dépendance externe |
| IA utilisée comme évaluateur de règle | Résultats instables et impossibles à reproduire |
| Règles codées en dur en Python | Moins configurables, moins traçables |
| Moteur de politiques externe (OPA/Rego) | Sur-dimensionné pour le MVP |
| Mélange des résultats IA et déterministes | Perte de traçabilité et de confiance |

## Conséquences positives

- Contrôles reproductibles et auditables.
- CI déterministe sans clé API.
- Résultats IA clairement identifiés comme consultatifs.
- Règles modifiables sans redéploiement du moteur.
- Base saine pour une future gouvernance et un futur Architecture Drift.

## Conséquences négatives

- Deux systèmes à maintenir et à documenter.
- Le rapport doit gérer plusieurs statuts et provenances.
- L'IA ne peut pas corriger automatiquement une règle.

## Points de vigilance

- Ne jamais laisser l'IA modifier un `RuleResult`.
- Ne jamais fusionner silencieusement un finding IA avec une violation déterministe.
- Toujours distinguer `MODEL_OBSERVATION` et `AI_INFERENCE`.
- Les informations manquantes doivent être signalées, pas inventées.
- Les erreurs `ERROR` du moteur doivent faire échouer le contrôle.

## Références

- [Spécification MVP](../specifications/mvp.md)
- [CLAUDE.md](../../CLAUDE.md)
