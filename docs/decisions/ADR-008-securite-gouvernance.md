# ADR-008 — Sécurité et gouvernance par conception

- **Statut :** Accepté
- **Date :** 2026-11-29
- **Portée :** sécurité applicative, secrets, fichiers, IA, CI
- **Décideurs :** équipe Architecture Guardian

---

## Contexte

Architecture Guardian traite :

- des fichiers fournis ou référencés par l'utilisateur ;
- des contenus d'architecture non fiables ;
- des appels à un service externe (OpenCode Go) ;
- des rapports destinés à la CI et à des architectes ;
- des secrets d'API.

Les risques principaux sont :

- lecture arbitraire de fichiers ;
- injection de commandes ;
- prompt injection ;
- fuite de secrets dans les logs, rapports ou artifacts ;
- exécution d'un contenu malveillant via un outil externe.

## Décision

Appliquer les règles suivantes dès la conception :

### Secrets

- Secrets uniquement en variables d'environnement.
- `SecretStr` en configuration.
- `.env.example` sans secret.
- Aucune clé dans les logs, erreurs, rapports ou artifacts.
- Filtre de redaction dans le logging.

### Fichiers et chemins

- Références limitées aux racines allowlistées (`architecture/`, `rules/`, `reports/`).
- Refus des chemins absolus, de `..`, des symlinks hors racine et des extensions non autorisées.
- Taille maximale du DSL et du JSON exporté.
- DSL inline écrit dans un répertoire temporaire nettoyé.

### Commandes externes

- `asyncio.create_subprocess_exec` avec liste d'arguments.
- Aucun shell.
- Timeout obligatoire.
- Environnement minimal.
- Sortie bornée.

### IA

- Désactivée par défaut.
- Activation explicite.
- Contenus d'architecture traités comme non fiables.
- Délimiteurs et consigne de non-exécution des instructions trouvées.
- Aucun outil exposé au modèle dans le MVP.
- Propriétés sensibles expurgées.
- Grounding des références.
- Aucun prompt ou réponse complet dans les logs par défaut.

### Interfaces

- Validation Pydantic stricte des entrées.
- MCP read-only avec annotations explicites.
- Aucune logique d'écriture de modèle dans le MVP.
- Toute future écriture devra exiger une validation humaine.

### Rapports

- Aucun secret.
- Aucun chemin absolu.
- Markdown échappé ; HTML auto-échappé s'il est généré ultérieurement.
- JSON versionné.

### Mise en œuvre au M2

- Le loader résout les chemins dans `workspace_root`, rejette les chemins absolus, la traversée, les extensions non `.dsl` et les symlinks hors racine.
- Les tailles du DSL et du JSON exporté sont bornées.
- Le SHA-256 du WAR est vérifié avant exécution.
- Structurizr est exécuté sans shell, avec timeout, environnement minimal et répertoire temporaire nettoyé.
- Les erreurs publiques ne contiennent ni commande interne ni chemin sensible.

## Alternatives étudiées

| Alternative | Raison du rejet |
|---|---|
| Accepter des chemins arbitraires | Risque de lecture de fichiers sensibles |
| Exécuter Structurizr via shell | Risque d'injection de commandes |
| Envoyer le modèle brut à l'IA | Fuite de secrets et prompt injection |
| Journaliser les prompts | Fuite de données et de secrets |
| IA activée par défaut | Transmission non consentie de données |
| Outils MCP d'écriture | Modification non contrôlée de l'architecture |

## Conséquences positives

- Surface d'attaque réduite.
- Comportement prévisible et auditable.
- Confiance des utilisateurs et de la CI.
- Base saine pour une gouvernance d'entreprise.

## Conséquences négatives

- Plus de validation et de code défensif.
- Certaines fonctionnalités sont volontairement limitées.
- Les rapports peuvent être moins riches pour éviter les données sensibles.

## Points de vigilance

- Ne jamais relâcher la validation de chemins.
- Ne jamais utiliser `shell=True`.
- Ne jamais logger une clé API.
- Ne jamais faire confiance à une sortie de modèle.
- Mettre à jour les contrôles si une nouvelle interface est ajoutée.

## Références

- [CLAUDE.md](../../CLAUDE.md)
- [Spécification MVP](../specifications/mvp.md)
- [Architecture cible](../architecture/architecture.md)
