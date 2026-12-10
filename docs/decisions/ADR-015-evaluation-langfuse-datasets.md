# ADR-015 — Évaluation de M4 via Langfuse Datasets

## Statut

Accepté.

## Contexte

M4 produit une analyse qualitative non déterministe. Les tests unitaires
vérifient le contrat, pas la qualité des risques et recommandations. Un dataset
Langfuse de 10 cas synthétiques permet de mesurer la détection, la sévérité, les
preuves et les faux positifs sur le véritable moteur M4.

## Décision

1. Créer un module **edge** `architecture_guardian/evaluation/` qui dépend de
   Langfuse, de l’application et du domaine, mais dont aucune couche métier ne
   dépend.
2. Utiliser `DatasetClient.run_experiment` pour créer une expérience Langfuse,
   des traces par item et des scores item/run.
3. Construire un `EvaluationReport` synthétique à partir des seuls éléments et
   relations du dataset. Ne jamais transmettre à M4 :
   `expected_output`, `evaluation_context`, `scenario`, `description` du cas ni
   les métadonnées révélant l’attendu.
4. Rendre les descriptions de relations configurables :
   - **B (défaut)** : conservées, car elles portent des faits architecturaux
     légitimes (protocole, synchronisme, rôle) ;
   - **A** : omises pour un contrôle de biais.
   Documenter que M4-001/M4-002 sont facilités en B et que M4-006/M4-010
   deviennent indémontrables en A.
5. Respecter les types du domaine : `Person` → `PERSON`, `Software System` →
   `SOFTWARE_SYSTEM`, `Container` → `CONTAINER`, `Database` → `CONTAINER` avec
   technologie `Database`. Les containers orphelins sont rattachés à un software
   system synthétique ; aucun invariant n’est contourné.
6. Rejeter les cas dont les relations référencent des éléments non déclarés,
   sans inventer d’éléments. Un cas invalide n’appelle jamais M4, compte dans
   `completion_rate` et est exclu des dénominateurs de qualité.
7. Définir des métriques déterministes : `risk_detection_rate` (recall),
   `severity_accuracy`, `evidence_grounding`, `false_discovery_rate`,
   `completion_rate`. Les dénominateurs nuls produisent N/A ; aucun score
   artificiel.
8. Rendre le LLM-as-a-Judge optionnel, désactivé par défaut, avec un modèle
   distinct si possible, une grille 1–5 et une justification enregistrée.
9. Exiger `--execute` pour tout appel IA réel ; le dry-run valide le dataset
   sans appel IA.

## Justification

- Le module reste hors du cœur hexagonal ; le test d’import interdit aux couches
  métier de l’importer.
- Le dataset n’est pas un workspace Structurizr ; l’adapter est nécessaire et
  doit respecter les invariants du domaine.
- Les descriptions de cas révèlent souvent le défaut attendu ; elles sont
  exclues. Les descriptions de relations sont un compromis explicite entre
  réalisme (B) et contrôle du biais (A).
- Les types `Database` n’ont pas d’équivalent dédié dans le domaine ; le type
  C4 `CONTAINER` avec technologie `Database` est la représentation correcte.
- Les métriques sont déterministes et reproductibles ; seul le juge est
  subjectif et explicitement optionnel.

## Conséquences

- Le dataset doit rester synthétique et ne pas contenir de données sensibles.
- Un cas mal formé est signalé, pas corrigé automatiquement. M4-004 reste
  `DATASET_INVALID` tant que le dataset n’est pas corrigé côté Langfuse.
- Les scores A et B ne doivent pas être comparés comme deux vérités absolues :
  ils mesurent des contextes différents.
- Les comparaisons de modèles/prompts se font dans l’UI Langfuse via des
  `run_name` distincts.
- Aucun mécanisme de modification automatique des prompts ou des modèles n’est
  introduit.
