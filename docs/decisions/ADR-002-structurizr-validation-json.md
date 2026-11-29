# ADR-002 — Structurizr officiel, validation DSL et export JSON

- **Statut :** Accepté — compatibilité d'exécution à vérifier au Milestone 2
- **Date :** 2026-11-29
- **Portée :** chargement et validation des modèles C4
- **Décideurs :** équipe Architecture Guardian

---

## Contexte

Le projet doit charger un workspace Structurizr DSL et en extraire une représentation exploitable pour les contrôles architecturaux.

Contraintes :

- ne pas développer de parser DSL artisanal à base de regex ;
- utiliser les fonctionnalités natives de l'outil officiel ;
- obtenir une représentation JSON stable ;
- isoler Structurizr derrière un port pour que le domaine n'en dépende pas.

L'ancien `structurizr-cli` (dernière release v2025.11.09) est annoncé en fin de vie par Structurizr. La documentation officielle actuelle décrit un outil consolidé **Structurizr 2026.09.19** distribué en image Docker et en war Java 21+.

## Décision

Utiliser l'outil officiel **Structurizr 2026.09.19** via son war Java :

```bash
java -jar structurizr.war validate -workspace <fichier.dsl>
java -jar structurizr.war export -workspace <fichier.dsl> -format json -output <répertoire>
```

- Version épinglée : `2026.09.19`.
- URL épinglée : `https://download.structurizr.com/structurizr-2026.09.19.war`.
- Prérequis : Java 21+.
- L'adaptateur `CliWorkspaceLoader` encapsule totalement Structurizr.
- Le JSON exporté est mappé vers `ArchitectureModel` par `JsonWorkspaceMapper`.
- Le domaine ne connaît ni Java, ni Structurizr, ni le format JSON externe.
- Le sous-processus est exécuté sans shell, avec timeout, environnement minimal et nettoyage des fichiers temporaires.
- Une empreinte SHA-256 du war sera calculée et épinglée au M1/M2.

### Vérifications documentaires réalisées

- La documentation officielle décrit les commandes `validate`, `export` et le format `json`.
- L'URL du war épinglé répond en HTTP avec une taille de **220 836 070 octets**.
- Aucun fichier `.sha256` n'est publié à l'URL testée ; l'empreinte devra être calculée localement.
- Java 27 est installé sur le poste ; la compatibilité d'exécution reste à vérifier.
- L'image Docker officielle `structurizr/structurizr:2026.09.19` est une alternative de repli.

**Ce qui n'est pas encore validé :** l'exécution réelle du war, la compatibilité Java 27, le nom et le contenu exact du fichier JSON exporté, et le mapping complet du modèle. Ces points seront testés au M2 et ne doivent pas être présentés comme acquis.

## Alternatives étudiées

| Alternative | Raison du rejet |
|---|---|
| Ancien `structurizr-cli` v2025.11.09 | Fin de vie annoncée ; orientations officielles vers l'outil consolidé |
| Parser DSL maison | Interdit par la mission ; fragile et coûteux |
| Structurizr Server / API | Sur-dimensionné pour un POC local et CI |
| Bibliothèque Java appelée directement | Complexité d'intégration Python/Java supérieure au war |
| Extraction par regex du DSL | Non fiable, non maintenable |

## Conséquences positives

- Aucun parser DSL à maintenir.
- Validation et export délégués à l'outil officiel, sous réserve de validation d'exécution au M2.
- Représentation JSON complète et documentée.
- Domaine indépendant de Structurizr.
- Possibilité d'utiliser l'image Docker en CI ou le war en local.

## Conséquences négatives

- Dépendance à Java 21+.
- War volumineux (~220 Mo) : image Docker plus lourde.
- Gestion des sous-processus, timeouts et erreurs de l'outil.
- Format JSON à mapper et à tester.
- L'outil consolidé est récent : l'API de commande doit être vérifiée en exécution.

## Points de vigilance

- Tester Java 27 au M2 ; si incompatibilité, installer Temurin 21.
- Utiliser exclusivement l'URL épinglée, pas l'alias `structurizr.war` (taille observée différente).
- Ne jamais passer de contenu utilisateur directement en argument de shell.
- Borner la taille du DSL et du JSON exporté.
- Vérifier le nom exact du fichier JSON produit dans le répertoire d'export.
- Documenter les constructions C4 non mappées sans les inventer.

## Références

- [Documentation Structurizr — commandes](https://docs.structurizr.com/commands)
- [Documentation Structurizr — binaires](https://docs.structurizr.com/binaries)
- [Documentation Structurizr — export](https://docs.structurizr.com/export)
- [Architecture cible](../architecture/architecture.md)
