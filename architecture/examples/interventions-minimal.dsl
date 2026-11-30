workspace "Gestion des Interventions — Minimale" "Exemple avec règles non applicables" {
    model {
        client = person "Client" "Client utilisant le système" {
            properties {
                "architecture.id" "person-client"
            }
        }

        system = softwareSystem "Système minimal" "Système sans API ni base de données" {
            properties {
                "architecture.id" "system-minimal"
            }

            batch = container "Traitement batch" "Traitement périodique" "Python" {
                tags "batch"
                properties {
                    "architecture.id" "container-batch"
                }
            }
        }

        client -> system "Utilise le système" "HTTPS" {
            properties {
                "architecture.id" "rel-client-system"
                "protocol" "HTTPS"
            }
        }
    }

    views {
        systemContext system "SystemContext" {
            include *
            autolayout
        }

        container system "Containers" {
            include *
            autolayout
        }
    }
}
