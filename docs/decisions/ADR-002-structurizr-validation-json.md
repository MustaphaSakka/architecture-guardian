# ADR-002 — Structurizr officiel, validation DSL et export JSON

- **Statut :** Accepté — exécution, export et mapping validés au Milestone 2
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
- SHA-256 épinglé : `AC1A2806E246364B88261A542A36CA7F3006EF48E5DE68830AFA8672F58690F1`.
- Prérequis : Java 21+ ; Java 27 validé localement, Java 21 dans Docker.
- L'adaptateur `CliWorkspaceLoader` encapsule totalement Structurizr.
- Le JSON exporté est mappé vers `ArchitectureModel` par `JsonWorkspaceMapper`.
- Le domaine ne connaît ni Java, ni Structurizr, ni le format JSON externe.
- Le sous-processus est exécuté sans shell, avec timeout, environnement minimal et nettoyage des fichiers temporaires.
- Une empreinte SHA-256 du war sera calculée et épinglée au M1/M2.

### Vérifications réalisées au M2

- L'URL du war épinglé répond en HTTP avec une taille de **220 836 070 octets**.
- SHA-256 calculé et épinglé : `AC1A2806E246364B88261A542A36CA7F3006EF48E5DE68830AFA8672F58690F1`.
- Aucun fichier `.sha256` n'est publié à l'URL testée ; l'empreinte est calculée localement et vérifiée par le script d'installation et le loader.
- `java -jar structurizr-2026.09.19.war version` fonctionne avec Java 27.
- `validate -workspace architecture/workspace.dsl` retourne 0 sur un DSL valide et 1 sur `examples/invalid.dsl`.
- `export -workspace ... -format json -output ...` produit un fichier `<nom-du-dsl>.json`.
- Le JSON produit est mappé : 22 éléments, 20 relations, 4 vues (context, container, component, deployment), 3 nœuds de déploiement et 4 instances de containers.
- L'image Docker utilise Java 21 et le même WAR vérifié.

**Limites validées :** `customElements` et `softwareSystemInstances` ne sont pas mappés ; la documentation et la configuration Structurizr ne sont pas dupliquées ; les identifiants Structurizr ne sont pas garantis stables entre exports.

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
- Validation, export et mapping validés avec l'outil officiel au M2.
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

- Java 27 est validé localement ; Java 21 est utilisé dans l'image Docker.
- Utiliser exclusivement l'URL épinglée, pas l'alias `structurizr.war` (taille observée différente).
- Ne jamais passer de contenu utilisateur directement en argument de shell.
- Borner la taille du DSL et du JSON exporté.
- Le nom du fichier JSON dépend du nom du DSL ; le loader scanne le répertoire d'export et exige un seul fichier.
- Documenter les constructions C4 non mappées sans les inventer.

## Références

- [Documentation Structurizr — commandes](https://docs.structurizr.com/commands)
- [Documentation Structurizr — binaires](https://docs.structurizr.com/binaries)
- [Documentation Structurizr — export](https://docs.structurizr.com/export)
- [Architecture cible](../architecture/architecture.md)
