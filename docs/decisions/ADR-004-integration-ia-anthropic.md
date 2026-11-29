# ADR-004 — Intégration IA directe avec le SDK Anthropic

- **Statut :** Accepté — intégration réelle, modèle et effort à valider au Milestone 4
- **Date :** 2026-11-29
- **Portée :** analyse qualitative optionnelle
- **Décideurs :** équipe Architecture Guardian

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
- traçabilité des recommandations.

## Décision

Utiliser directement le **SDK Anthropic Python** (`anthropic` 2.14+) :

- client `AsyncAnthropic` ;
- modèle **configurable** ; aucun modèle définitif n'est figé au M0 ;
- thinking adaptatif ;
- effort **configurable** ; `high` est un candidat, pas une décision finale ;
- choix du modèle et de l'effort au M4, après comparaison qualité / latence / coût ;
- aucun appel IA réel nécessaire pour développer ou tester M1 à M3 ;
- appel unique via `client.messages.parse(..., output_format=ArchitectureAnalysis)` ;
- validation Pydantic stricte de la réponse ;
- mode `MockAIAnalyzer` obligatoire pour les tests ;
- port `AIAnalyzer` indépendant du SDK ;
- activation explicite via `GUARDIAN_AI_ENABLED=true` ;
- aucun framework d'orchestration d'agents dans le MVP.

### Traçabilité

Chaque finding doit référencer, lorsque possible :

- composant(s) concerné(s) ;
- relation(s) concernée(s) ;
- règle(s) associée(s) ;
- preuves dans le modèle ;
- recommandation ;
- niveau de confiance ;
- source (`MODEL_OBSERVATION` ou `AI_INFERENCE`).

Les références inconnues sont retirées, consignées dans `grounding_warnings` et le finding est marqué non ancré.

### Sécurité

- L'IA est désactivée par défaut.
- Les descriptions et propriétés sont des données non fiables.
- Les propriétés sensibles sont expurgées.
- Les prompts contiennent des délimiteurs explicites et interdisent de suivre des instructions trouvées dans le modèle.
- Aucun outil n'est exposé au modèle dans le MVP.
- Aucune clé, aucun prompt complet et aucune réponse complète dans les logs par défaut.

## Alternatives étudiées

| Alternative | Raison du rejet |
|---|---|
| Framework d'agents (LangChain, LlamaIndex, etc.) | Complexité et dépendances injustifiées pour un appel unique |
| Agent autonome avec outils MCP | Hors MVP ; l'architecture doit seulement le permettre plus tard |
| Appel HTTP brut | Perte des helpers SDK, de la typisation et de la gestion d'erreurs |
| Modèle local | Non requis ; qualité et exploitation non démontrées |
| Sortie texte libre | Non exploitable et non validable |
| Fusion des résultats IA et déterministes | Perte de traçabilité |

## Conséquences positives

- Intégration simple, explicite et maîtrisée.
- Sortie structurée et validée.
- Tests sans réseau.
- Port permettant une future évolution vers un agent à outils.
- Séparation claire entre conformité et analyse qualitative.

## Conséquences négatives

- Dépendance à un service externe pour l'analyse IA.
- Coût variable selon le modèle et l'effort.
- Maintenance du prompt et du schéma de réponse.
- Risque résiduel d'hallucination malgré le grounding.
- Le modèle, l'effort et le budget seront choisis au M4, après benchmark.

## Points de vigilance

- Choisir le modèle et l'effort au M4 après benchmark ; ne pas présenter la compatibilité réelle comme validée avant.
- Gérer explicitement les erreurs, timeouts, rate limits, refus et `max_tokens`.
- Ne jamais transmettre de secret ou de donnée confidentielle sans activation explicite.
- Ne jamais présenter une inférence comme un fait.
- Ne pas implémenter la boucle d'outils dans le MVP.

## Références

- [Spécification MVP](../specifications/mvp.md)
- [Architecture cible](../architecture/architecture.md)
- [CLAUDE.md](../../CLAUDE.md)
