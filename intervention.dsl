
workspace "Gestion des interventions" "Modèle C4 d'un système de gestion des interventions sur un réseau de distribution" {

    model {
        client = person "Client" "Signale un besoin d'intervention."

        dispatcher = person "Agent de planification" "Qualifie les demandes et affecte les interventions."

        technician = person "Technicien terrain" "Réalise les interventions sur le réseau."

        interventionSystem = softwareSystem "Système de gestion des interventions" "Gère le cycle de vie des interventions sur le réseau de distribution." {

            webApp = container "Portail de gestion" "Interface utilisée par les agents pour gérer les demandes et les interventions." "Vue.js"

            mobileApp = container "Application mobile terrain" "Application utilisée par les techniciens pour consulter et mettre à jour leurs interventions." "Application mobile"

            backend = container "API de gestion des interventions" "Expose les fonctionnalités métier de gestion des interventions." "PHP / Symfony" {

                requestComponent = component "Gestion des demandes" "Enregistre et qualifie les demandes d'intervention." "Symfony Service"

                planningComponent = component "Planification des interventions" "Planifie les interventions et gère leur affectation." "Symfony Service"

                assignmentComponent = component "Gestion des affectations" "Associe les interventions aux techniciens." "Symfony Service"

                executionComponent = component "Suivi des interventions" "Gère le suivi et la clôture des interventions." "Symfony Service"

                historyComponent = component "Historique des interventions" "Conserve les informations relatives aux interventions réalisées." "Symfony Service"
            }

            database = container "Base de données des interventions" "Stocke les demandes, les interventions, les affectations et leur historique." "PostgreSQL" {
                tags "Database"
            }
        }

        gisSystem = softwareSystem "Système cartographique" "Fournit les informations géographiques du réseau."

        notificationSystem = softwareSystem "Service de notification" "Envoie des notifications aux clients et aux agents."

        client -> webApp "Soumet une demande d'intervention" "HTTPS"

        dispatcher -> webApp "Gère les demandes et planifie les interventions" "HTTPS"

        technician -> mobileApp "Consulte et met à jour ses interventions" "HTTPS"

        webApp -> backend "Transmet les demandes de gestion" "HTTPS / JSON"

        mobileApp -> backend "Consulte et met à jour les interventions" "HTTPS / JSON"

        backend -> database "Lit et écrit les données" "SQL"

        backend -> gisSystem "Consulte les informations géographiques" "HTTPS / JSON"

        backend -> notificationSystem "Déclenche les notifications" "HTTPS / JSON"

        requestComponent -> planningComponent "Transmet les demandes qualifiées"

        planningComponent -> assignmentComponent "Demande l'affectation des interventions"

        assignmentComponent -> executionComponent "Transmet les interventions affectées"

        executionComponent -> historyComponent "Enregistre les interventions réalisées"

        requestComponent -> database "Enregistre les demandes"

        planningComponent -> database "Enregistre les plannings"

        assignmentComponent -> database "Enregistre les affectations"

        executionComponent -> database "Met à jour les interventions"

        historyComponent -> database "Enregistre l'historique"
    }

    views {

        systemContext interventionSystem "SystemContext" {
            include *
            autoLayout
        }

        container interventionSystem "Containers" {
            include *
            autoLayout
        }

        component backend "BackendComponents" {
            include *
            autoLayout
        }

        styles {
            element "Person" {
                shape person
            }

            element "Database" {
                shape cylinder
            }
        }
    }
}
