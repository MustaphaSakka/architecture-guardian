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
   `expected_output`, `evaluation_context`, `scenario`, `description` ni les
   métadonnées révélant l’attendu.
4. Mapper `Database` vers `CONTAINER` avec la technologie `Database`, et
   rattacher les containers orphelins à un software system synthétique.
5. Rejeter les cas dont les relations référencent des éléments non déclarés,
   sans inventer d’éléments.
6. Définir des métriques déterministes : `risk_detection_rate` (recall),
   `severity_accuracy`, `evidence_grounding`, `false_discovery_rate`,
   `completion_rate`. Les dénominateurs nuls produisent N/A.
7. Rendre le LLM-as-a-Judge optionnel, désactivé par défaut, avec un modèle
   distinct si possible, une grille 1–5 et une justification enregistrée.
8. Exiger `--execute` pour tout appel IA réel ; le dry-run valide le dataset
   sans appel IA.

## Justification

- Le module reste hors du cœur hexagonal ; le test d’import interdit aux couches
  métier de l’importer.
- Le dataset n’est pas un workspace Structurizr ; l’adapter est nécessaire et
  doit respecter les invariants du domaine.
- Les descriptions d’entrée révèlent souvent le défaut attendu ; les exclure
  évite une évaluation biaisée.
- Les métriques sont déterministes et reproductibles ; seul le juge est
  subjectif et explicitement optionnel.

## Conséquences

- Le dataset doit rester synthétique et ne pas contenir de données sensibles.
- Un cas mal formé est signalé, pas corrigé automatiquement.
- Les comparaisons de modèles/prompts se font dans l’UI Langfuse via des
  `run_name` distincts.
- Aucun mécanisme de modification automatique des prompts ou des modèles n’est
  introduit.
