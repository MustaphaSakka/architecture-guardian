workspace "Gestion des Interventions — Incomplète" "Exemple volontairement incomplet pour les diagnostics" {
    model {
        user = person "Utilisateur" "Utilise le système"

        system = softwareSystem "Système incomplet" "Système avec des informations manquantes" {
            api = container "API" "API sans technologie déclarée"
            database = container "Base de données" "Stockage" "PostgreSQL"
        }

        user -> system "Utilise"
        api -> database "Lit et écrit"
    }

    views {
        systemContext system "Context" {
            include *
        }
    }
}
