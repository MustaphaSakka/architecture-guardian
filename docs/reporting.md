# Reporting — M6/M7

> **Statut :** implémenté et validé au M6 ; contrat `schema_version` 1.1 depuis le M7.
> Les rapports sont générés depuis les résultats existants de M2, M3 et M4, sans second
> modèle métier et sans relancer les analyses. Le M7 ne modifie pas le rendu Markdown.

---

## 1. Principe

```text
LoadedArchitecture / EvaluationReport / ArchitectureAnalysisReport
        │
        ▼
ReportBuilder (références, aucune copie métier)
        │
        ▼
ReportDocument
        │
        ├── JsonReportRenderer     → contrat stable schema_version 1.1
        └── MarkdownReportRenderer → rapport lisible et échappé
```

- `ReportDocument` est une enveloppe immuable qui référence les objets existants.
- `ReportBuilder` ne recharge rien et ne réévalue jamais M3.
- `ReportService` sélectionne un `ReportRenderer` injecté.
- REST et CLI utilisent exactement le même `ReportService`.

---

## 2. Contrat JSON

Format canonique, versionné par `schema_version`. Le rendu est UTF-8, indenté, avec un
ordre de champs stable. L'exemple ci-dessous est **abrégé** : les tableaux `elements`,
`relationships`, `results` et `views` sont tronqués.

```json
{
  "schema_version": "1.1",
  "generated_at": "2026-12-02T21:25:42Z",
  "application": {
    "name": "architecture-guardian",
    "version": "0.1.0",
    "environment": "development"
  },
  "analysis_type": "evaluate",
  "architecture": {
    "id": "0",
    "name": "Gestion des Interventions",
    "description": "Architecture de référence neutre pour Architecture Guardian",
    "source_path": "workspace.dsl",
    "counts": {
      "elements": 22,
      "relationships": 20,
      "views": 4
    },
    "elements_by_type": {
      "COMPONENT": 3,
      "CONTAINER": 6,
      "CONTAINER_INSTANCE": 4,
      "DEPLOYMENT_NODE": 3,
      "PERSON": 3,
      "SOFTWARE_SYSTEM": 3
    },
    "views": [
      {
        "key": "Containers",
        "name": "Container View: Système de gestion des interventions",
        "type": "CONTAINER",
        "environment": null
      }
    ],
    "elements": [
      {
        "id": "1",
        "architecture_id": "person-client",
        "type": "PERSON",
        "name": "Client",
        "description": "Client demandant une intervention",
        "technology": "",
        "parent_id": null
      },
      {
        "id": "3",
        "architecture_id": "container-api",
        "type": "CONTAINER",
        "name": "API",
        "description": "API REST",
        "technology": "Python",
        "parent_id": "2"
      }
    ],
    "relationships": [
      {
        "id": "r1",
        "architecture_id": null,
        "source_id": "3",
        "destination_id": "4",
        "description": "Lit et écrit",
        "technology": "JDBC"
      }
    ]
  },
  "structurizr_version": "2026.09.19",
  "mapping_diagnostics": [],
  "deterministic_validation": {
    "global_status": "PASS",
    "quality_gate": {
      "status": "PASS",
      "blocking_severities": ["HIGH", "CRITICAL"],
      "blocking_rule_ids": [],
      "fail_on_inconclusive": false,
      "reason": "No blocking result."
    },
    "summary": {
      "rules_evaluated": 7,
      "passed": 7,
      "failed": 0,
      "inconclusive": 0,
      "not_applicable": 0,
      "errors": 0,
      "violations_by_severity": {}
    },
    "results": [],
    "disabled_rule_ids": ["ARCH-003"]
  },
  "ai_analysis": null
}
```

### Règles de stabilité

- `schema_version` est un contrat public. Tout changement incompatible doit changer la
  version.
- Les noms et types de champs sont stables.
- `analysis_type` vaut `load`, `evaluate` ou `analyze`.
- `deterministic_validation` est `null` pour un rapport de chargement.
- `ai_analysis` est `null` pour `load` et `evaluate`.
- Aucun chemin absolu, secret, prompt IA ou réponse brute.
- `source_path` est le chemin logique relatif, jamais le chemin résolu.

> Les tableaux `elements` et `relationships` sont tronqués dans cet extrait ; le
> rapport réel contient tous les éléments et relations du modèle.

### Version 1.1 — éléments et relations C4

La version 1.1 du contrat ajoute, de façon compatible, deux listes dans
`architecture` :

- `elements[]` : `id`, `architecture_id`, `type`, `name`, `description`,
  `technology`, `parent_id` ;
- `relationships[]` : `id`, `architecture_id`, `source_id`, `destination_id`,
  `description`, `technology`.

Les deux listes sont triées par `id`. Les champs optionnels absents valent
`null`. Aucun champ existant n'est renommé, supprimé ou modifié ; les sections M3
et M4 ainsi que le rendu Markdown restent inchangés. La version 1.0 correspond au
contrat livré au M6 ; la version 1.1 est le contrat courant.

---

## 3. Séparation M3 / M4

- `deterministic_validation` contient uniquement M3 : statut global, Quality Gate,
  synthèse, résultats, findings, recommandations, règles désactivées.
- `ai_analysis` contient uniquement M4 : statut, évaluation globale, risques,
  recommandations, observations, hypothèses, informations manquantes, grounding,
  métadonnées fournisseur/modèle.
- Une recommandation M4 n'est jamais présentée comme une violation M3.
- Une analyse M4 `SKIPPED` ou `FAILED` conserve la section M3 et ne produit aucun faux
  risque.

---

## 4. Markdown

Le rapport Markdown contient, selon le type :

- un titre et les métadonnées (application, version, environnement, date, Structurizr,
  chemin logique) ;
- l'architecture : identité, volumétrie, éléments par type, vues ;
- les diagnostics de mapping ;
- la section **Validation déterministe (M3)** : statut global, Quality Gate, synthèse,
  violations par sévérité, résultats et findings ;
- la section **Analyse qualitative (M4) — consultative** : rappel explicite que M4 ne
  remplace pas M3, statut, évaluation globale, métadonnées, risques, recommandations,
  observations, hypothèses, informations manquantes et avertissements.

Les contenus non fiables (noms, descriptions, messages, textes IA) sont échappés :
HTML (`<`, `>`, `&`), barres de tableau, backticks et sauts de ligne. Aucun HTML brut
n'est généré.

---

## 5. Reproductibilité

- Les rapports sont construits à partir des résultats déjà obtenus.
- Les résultats, vues et éléments sont ordonnés de manière déterministe.
- `generated_at` est le seul champ variant ; il peut être injecté en test via une horloge
  fixe.
- Aucune analyse n'est relancée pour produire un rapport.
- Aucun historique ni stockage n'est introduit en M6.

---

## 6. Formats d'exécution

```powershell
# CLI
architecture-guardian evaluate workspace.dsl --format json
architecture-guardian analyze workspace.dsl --no-ai --format markdown

# REST
POST /api/v1/architectures/evaluate?format=json
POST /api/v1/architectures/analyze?format=markdown
```

L'interface web M7 utilise exactement ces endpoints pour ses exports. Elle ne génère ni
JSON ni Markdown côté navigateur : elle télécharge la réponse du backend et vérifie le
type MIME attendu. Une réponse `application/problem+json` reste une erreur.

---

## 7. Limites M6/M7

- Pas de HTML, PDF ni persistance.
- Pas de comparaison d'architectures dans le rapport.
- Le schéma JSON est documenté et validé par les tests de contrat, mais aucun
  validateur JSON Schema externe n'est imposé.
- Les identifiants d'analyse ne sont pas persistés.
