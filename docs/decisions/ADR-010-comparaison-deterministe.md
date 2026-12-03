# ADR-010 — Comparaison déterministe de deux architectures

- **Statut :** Accepté — **implémentation différée** ; aucun code livré à ce stade
- **Date :** 2026-11-29
- **Portée :** comparaison de modèles C4
- **Décideurs :** équipe Architecture Guardian

---

## Contexte

L'utilisateur souhaite conserver `compare_architectures` dans le MVP.

La comparaison doit rester simple, déterministe et isolée. Elle ne doit pas introduire de détection sémantique complexe ni dépendre de l'IA. Elle doit aussi éviter de présenter automatiquement un renommage comme une suppression suivie d'une création.

Les identifiants internes générés par Structurizr ne sont pas garantis stables entre deux exports. Une convention d'identifiant métier explicite est donc nécessaire pour les comparaisons récurrentes.

## Décision

Implémenter un cas d'utilisation unique `CompareArchitectures`, utilisé par REST (`POST /compare`), MCP (`compare_architectures`) et la CLI (`compare`). Aucune logique de diff ne doit être dupliquée dans les interfaces.

### Identité des éléments

Ordre de résolution :

1. **Identifiant explicite `architecture.id`** : propriété portée par l'élément. C'est la convention recommandée et la plus fiable.
2. **Identifiant Structurizr** : identifiant présent dans le JSON exporté, utilisé uniquement s'il existe dans les deux modèles et si le type d'élément correspond. Il est traité comme un indice de stabilité, pas comme une garantie absolue.
3. **Clé naturelle** : `(type, nom normalisé)`.
4. **Renommage possible** : après appariement, si un élément supprimé et un élément ajouté ont le même type et le même parent, et qu'ils sont les seuls candidats de ce groupe, ils sont exposés dans `possible_renames` avec une confiance `LOW`. Ils ne sont pas comptés comme ajout/suppression certains.

Normalisation des noms : Unicode NFC, trim, espaces multiples réduits, comparaison sensible à la casse par défaut.

Champs comparés pour une modification : `name`, `description`, `technology`, `tags`, `properties`, `parent`. Les tags sont normalisés en minuscules et triés ; les propriétés sont triées par clé.

### Identité des relations

Ordre de résolution :

1. **Identifiant explicite `architecture.id`** sur la relation.
2. **Identifiant Structurizr** présent dans les deux modèles.
3. **Clé naturelle** : `(clé source, clé destination, description normalisée)`.
4. **Renommage possible** : si une relation supprimée et une relation ajoutée ont la même source et la même destination, et qu'elles sont les seules candidates de ce groupe, elles sont exposées dans `possible_renames` avec une confiance `LOW`.

Les descriptions de relations utilisent la même normalisation que les noms. Les tags et propriétés suivent les mêmes règles de normalisation que pour les éléments.

Champs comparés pour une modification : `description`, `technology`, `tags`, `properties`, `source`, `destination`.

### Règles de classement

- Un renommage avec identifiant stable est une **modification**, pas une suppression + création.
- Sans identifiant stable, une paire ambiguë n'est **pas fusionnée silencieusement** : elle est signalée dans `possible_renames`.
- Une correspondance par clé naturelle reste déterministe et explicite (`match_basis`).
- Aucune similarité sémantique, aucun embedding, aucune IA.

### Portée

- Aucune analyse IA.
- Aucune analyse sémantique.
- Les vues ne sont pas comparées dans le MVP.
- Le résultat contient une synthèse chiffrée, y compris les `possible_renames`.
- Le diff est exposé via REST, MCP et CLI.
- Le cas d'utilisation est réutilisable pour une future détection d'Architecture Drift.

## Alternatives étudiées

| Alternative | Raison du rejet |
|---|---|
| Correspondance uniquement par `(type, nom)` | Un renommage devient une suppression + création |
| Correspondance uniquement par identifiant Structurizr | Identifiants non garantis stables entre exports |
| Similarité de noms / heuristique floue | Risque de faux positifs et de résultats non déterministes |
| Diff sémantique avec IA | Non déterministe, hors MVP |
| Diff textuel des fichiers DSL | Fragile et non structurel |
| Aucune comparaison | Fonctionnalité demandée par l'utilisateur |

## Conséquences positives

- Comparaison reproductible et testable.
- Renommages détectés lorsqu'un identifiant stable est disponible.
- Cas ambigus exposés explicitement au lieu d'être mal classés.
- Aucune dépendance externe.
- Même cas d'utilisation pour REST, MCP et CLI.
- Base réutilisable pour l'Architecture Drift.

## Conséquences négatives

- Les modèles doivent idéalement déclarer `architecture.id` pour une détection fiable des renommages.
- Les identifiants Structurizr peuvent être régénérés.
- Les `possible_renames` restent des candidats à faible confiance.
- Les changements sémantiques ne sont pas détectés.
- Les vues ne sont pas couvertes.

## Points de vigilance

- Documenter la convention `architecture.id` dans les workspaces de démonstration.
- Conserver les identifiants Structurizr et `architecture.id` lors du mapping JSON.
- Tester les cas de renommage, d'ajout, de suppression, de modification et d'ambiguïté.
- Ne jamais fusionner silencieusement une paire ambiguë.
- Ne pas introduire d'IA dans le diff.
- Isoler le diff dans un cas d'utilisation, pas dans les interfaces.
- Faire évoluer le modèle interne plutôt que coupler le diff à Structurizr.

## Références

- [Spécification MVP](../specifications/mvp.md)
- [Architecture cible](../architecture/architecture.md)
- [Roadmap](../roadmap.md)
