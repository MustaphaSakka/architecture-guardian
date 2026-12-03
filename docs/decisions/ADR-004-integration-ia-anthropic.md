# ADR-004 — Intégration IA via OpenCode Go et DeepSeek V4.1 Flash

- **Statut :** Accepté — adaptateur M4 implémenté ; test live non exécuté faute de clé `OPENCODE_API_KEY`
- **Date :** 2026-11-30 (remplace la décision Anthropic du 2026-11-29)
- **Portée :** analyse qualitative optionnelle
- **Décideurs :** équipe Architecture Guardian

> **Note :** le nom de fichier `ADR-004-integration-ia-anthropic.md` est conservé pour
> préserver l'historique et les liens. La décision courante porte bien sur **OpenCode Go
> et DeepSeek V4.1 Flash**, et remplace la décision Anthropic initiale.

---

## Contexte

Le MVP doit produire une analyse qualitative de l'architecture :

- cohérence générale ;
- dépendances et couplage ;
- séparation des responsabilités ;
- risques de scalabilité ;
- risques de sécurité visibles ;
- améliorations possibles.

Contraintes :

- pas de framework d'agents complexe ;
- sortie structurée et validée ;
- mode mock pour les tests ;
- IA désactivée par défaut ;
- aucune dépendance de l'IA pour les contrôles déterministes ;
- protection contre le prompt injection ;
- traçabilité des recommandations ;
- aucun secret dans les logs, rapports ou exceptions.

La décision initiale prévoyait le SDK Anthropic. Elle est remplacée par une intégration directe au fournisseur **OpenCode Go**, avec le modèle **DeepSeek V4.1 Flash**, sans SDK Anthropic et sans API officielle DeepSeek.

## Décision

### Fournisseur et modèle

- Fournisseur : **OpenCode Go**.
- Modèle initial : **`deepseek-v4.1-flash`**.
- API : **Chat Completions compatible OpenAI**.
- URL de base par défaut : **`https://opencode.ai/zen/go/v1`**, configurable par `GUARDIAN_AI_BASE_URL`.
- Endpoint effectif : `POST <base_url>/chat/completions`.
- Authentification : `Authorization: Bearer <OPENCODE_API_KEY>`.
- En-têtes obligatoires : `User-Agent: architecture-guardian/<version>` et `x-opencode-session: <identifiant opaque par analyse>`.
- Un seul appel HTTP sans état par analyse, sans outils, sans historique de conversation.
- Aucun SDK Anthropic, aucun SDK OpenAI, aucune API officielle DeepSeek.
- Transport : `httpx2` en infrastructure uniquement.

### Pourquoi l'URL de base est configurable

La documentation officielle OpenCode Go mentionne `https://opencode.ai/inference/go`. Les métadonnées du modèle `deepseek-v4.1-flash` publiées par `GET /v1/models` indiquent pour `chat-completions` :

```text
https://opencode.ai/inference/go/openai/v1
```

L'URL fournie pour le projet, `https://opencode.ai/zen/go/v1`, répond sur `/models` et accepte `POST /chat/completions` sans authentification avec un code `400`, mais elle n'est pas documentée. La documentation ne décrit pas explicitement le chemin `chat/completions`.

Conséquence : l'URL de base reste **configurable**, avec la valeur fournie par le projet comme défaut. Le fournisseur ne code aucun chemin en dur et peut basculer vers l'URL publiée dans les métadonnées sans modification du domaine ni de l'application.

### Sortie structurée

Les métadonnées du modèle déclarent `structured_output: true`, mais la documentation ne précise pas :

- le comportement exact de `response_format` ;
- la prise en charge de JSON Schema ;
- les codes d'erreur `429` et les limites de débit détaillées.

Décision conservatrice :

- **JSON simple** demandé par le prompt ;
- validation **Pydantic stricte** avec `extra="forbid"` ;
- extraction tolérante d'un unique bloc JSON éventuellement entouré de balises Markdown ;
- `response_format: {"type": "json_object"}` **optionnel** via `GUARDIAN_AI_RESPONSE_FORMAT=json_object` ;
- aucun JSON Schema supposé ou envoyé ;
- toute réponse non conforme produit `AI_INVALID_RESPONSE` et n'est jamais interprétée partiellement.

### Raisonnement et limites de tokens

Les métadonnées vérifiées le 2026-11-30 indiquent :

- contexte : `1 000 000` tokens ;
- sortie : `384 000` tokens ;
- raisonnement supporté avec les efforts `low`, `high`, `max` ;
- champ de raisonnement : `reasoning_content` ;
- API recommandée : `chat-completions`.

Le MVP :

- ne fixe aucun effort de raisonnement ;
- n'envoie aucun paramètre de raisonnement par défaut ;
- ignore `reasoning_content` et ne lit que `choices[0].message.content` ;
- borne la sortie avec `GUARDIAN_AI_MAX_OUTPUT_TOKENS` (défaut `16000`, configurable ; limite modèle `384000`) ;
- borne l'entrée avec `GUARDIAN_AI_MAX_INPUT_CHARS` (défaut `60000` caractères de contexte sérialisé).

### Architecture

- Port applicatif : `ArchitectureAnalysisProvider`.
- Adaptateurs :
  - `OpenCodeGoArchitectureAnalysisProvider` ;
  - `MockArchitectureAnalysisProvider` ;
  - `DisabledArchitectureAnalysisProvider`.
- Domaine : `ArchitectureAnalysisRequest`, `ArchitectureAnalysisReport`, `ArchitectureRisk`, `ArchitectureRecommendation`, `EvidenceReference`, statuts et énumérations.
- Application :
  - `AnalysisContextBuilder` : contexte sûr, expurgé, borné et déterministe ;
  - `AnalysisGroundingValidator` : suppression des références inconnues, calcul de `grounded` ;
  - `AnalyzeArchitecture` : orchestration d'un appel, isolation des erreurs.
- Aucun type OpenCode Go, `httpx2` ou Pydantic ne traverse le port.

### Séparation M3 / M4

- M3 reste **autoritaire** pour les règles, le statut global et le quality gate.
- M4 ne modifie jamais `EvaluationReport`, `RuleResult` ou `QualityGateResult`.
- Le rapport M4 est une section distincte, avec ses risques, recommandations, observations, hypothèses et avertissements de grounding.
- Une erreur M4 est isolée et ne change jamais le gate M3.

### Grounding

- Toute référence à un élément, une relation ou une règle est vérifiée contre le modèle C4 et le rapport M3.
- Les références inconnues sont retirées et consignées dans `grounding_warnings`.
- `grounded` est calculé par l'application, jamais accepté du modèle.
- Un risque sans référence valide reste dans le rapport avec `grounded=false`.
- Une analyse n'est pas rejetée en bloc à cause de références inconnues.
- Une réponse dont le schéma est invalide ou incompatible est rejetée avec `AI_INVALID_RESPONSE`.

### Sécurité

- L'IA est désactivée par défaut (`GUARDIAN_AI_ENABLED=false`).
- La clé est lue via `SecretStr` et n'apparaît jamais dans les logs, rapports ou exceptions.
- Les propriétés sensibles (`password`, `secret`, `token`, `key`, `connection_string`, etc.) sont expurgées avant sérialisation.
- Les descriptions, noms, tags et propriétés sont traités comme des **données non fiables**.
- Le prompt système interdit de suivre les instructions trouvées dans le modèle.
- Le contexte est délimité par un nonce aléatoire par requête.
- Aucun outil n'est exposé au modèle.
- Aucun prompt complet, aucune réponse complète et aucun en-tête d'authentification ne sont journalisés.
- Aucune boucle de requêtes pour contourner les limites du fournisseur : un seul appel par analyse.

### Exploitation

- Le mode **mock** est déterministe, sans réseau et sans clé.
- Le mode **disabled** retourne `SKIPPED` avec `AI_DISABLED`.
- Le test live est marqué `live_ai`, nécessite `GUARDIAN_AI_LIVE_TESTS=true` et `OPENCODE_API_KEY`, et n'est jamais exécuté automatiquement.
- L'utilisation déployée est soumise aux conditions et limites d'usage d'OpenCode Go. Les quotas et la politique de rétention du fournisseur doivent être vérifiés avant tout usage réel.

## Alternatives étudiées

| Alternative | Raison du rejet |
|---|---|
| SDK Anthropic | Décision remplacée ; le fournisseur cible est OpenCode Go |
| API officielle DeepSeek | Non demandée ; le projet passe par OpenCode Go |
| SDK OpenAI | Dépendance supplémentaire inutile pour un seul endpoint compatible |
| Appel HTTP brut avec `urllib` | Gestion async, timeouts et transport moins lisible |
| JSON Schema imposé | Support non documenté et non vérifié en live |
| Sortie texte libre | Non exploitable et non validable |
| Framework d'agents (LangChain, LlamaIndex, etc.) | Complexité injustifiée pour un appel unique |
| Agent autonome avec outils MCP | Hors MVP |
| Fusion des résultats IA et déterministes | Perte de traçabilité et de séparation M3/M4 |

## Conséquences positives

- Fournisseur et modèle remplaçables par configuration.
- Aucun couplage du domaine ou de l'application à un SDK propriétaire.
- Un seul appel, sans état, facile à auditer et à tester.
- Mode mock reproductible sans réseau.
- Séparation stricte entre conformité déterministe et analyse qualitative.
- Grounding et avertissements explicites.

## Conséquences négatives

- Dépendance à un service externe pour l'analyse IA.
- Coût variable selon le modèle et les tokens.
- Maintenance du prompt et du schéma de réponse.
- Risque résiduel d'hallucination malgré le grounding.
- Support réel de `response_format` et du chemin `chat/completions` non vérifié en live.
- L'URL de base fournie n'est pas celle publiée dans les métadonnées du modèle ; un ajustement peut être nécessaire.
- Les conditions et limites d'OpenCode Go s'appliquent à l'usage déployé.

## Points de vigilance

- Ne jamais committer `OPENCODE_API_KEY`.
- Ne jamais journaliser la clé, les en-têtes, le prompt complet ou la réponse complète.
- Vérifier en live le chemin `chat/completions`, le comportement de `response_format` et les erreurs `429` avant de considérer l'intégration comme validée.
- Ne jamais présenter une inférence comme un fait.
- Ne jamais laisser M4 modifier le rapport M3 ou le quality gate.
- Ne pas ajouter de retry automatique contournant les limites du fournisseur.
- Mettre à jour cet ADR si le fournisseur, le modèle ou la stratégie de sortie structurée change.

## Vérifications effectuées le 2026-11-30

- `GET https://opencode.ai/zen/go/v1/models` : HTTP 200.
- `GET https://opencode.ai/inference/go/v1/models` : HTTP 200, même liste de modèles.
- `deepseek-v4.1-flash` présent, identifiant canonique `deepseek/deepseek-v4.1-flash-1017`.
- Métadonnées : `structured_output: true`, raisonnement `low|high|max`, champ `reasoning_content`, contexte `1 000 000`, sortie `384 000`.
- `POST /chat/completions` sans clé : HTTP 400 sur les variantes testées ; impossible de conclure sans authentification.
- `OPENCODE_API_KEY` absente : aucun appel live n'a été exécuté.

## Références

- [Documentation OpenCode Go](https://opencode.ai/docs/console/go/)
- [Spécification MVP](../specifications/mvp.md)
- [Architecture cible](../architecture/architecture.md)
- [Documentation de l'analyse IA](../ai-analysis.md)
- [CLAUDE.md](../../CLAUDE.md)
