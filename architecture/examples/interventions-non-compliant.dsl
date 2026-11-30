workspace "Gestion des Interventions — Non conforme" "Exemple avec violations volontaires" {
    model {
        client = person "Client" "Client demandant une intervention" {
            properties {
                "architecture.id" "person-client"
            }
        }

        planner = person "Agent de planification" "Planifie les interventions" {
            properties {
                "architecture.id" "person-planner"
            }
        }

        technician = person "Technicien terrain" "Réalise les interventions" {
            properties {
                "architecture.id" "person-technician"
            }
        }

        interventions = softwareSystem "Système de gestion des interventions" "Gère les interventions terrain" {
            properties {
                "architecture.id" "system-interventions"
            }

            portal = container "Portail de gestion" "Interface web de gestion" "Vue.js 3" {
                tags "frontend"
                properties {
                    "architecture.id" "container-portal"
                }
            }

            mobile = container "Application mobile terrain" "Application des techniciens" "Flutter" {
                tags "frontend,mobile"
                properties {
                    "architecture.id" "container-mobile"
                }
            }

            api = container "API de gestion des interventions" "API métier" "Python 3.13 / FastAPI" {
                tags "api,backend"
                properties {
                    "architecture.id" "container-api"
                }
            }

            database = container "Base de données" "Stockage des interventions" "MySQL 8" {
                tags "database"
                properties {
                    "architecture.id" "container-database"
                }
            }

            mapping = container "Service cartographique" "Calcul d'itinéraires" "Node.js" {
                tags "service"
                properties {
                    "architecture.id" "container-mapping"
                }
            }

            notification = container "Service de notification" "Notifications" "Python" {
                tags "service"
                properties {
                    "architecture.id" "container-notification"
                }
            }
        }

        client -> portal "Consulte ses interventions" "HTTPS" {
            properties {
                "architecture.id" "rel-client-portal"
                "protocol" "HTTPS"
            }
        }

        planner -> portal "Planifie les interventions" "HTTPS" {
            properties {
                "architecture.id" "rel-planner-portal"
                "protocol" "HTTPS"
            }
        }

        technician -> mobile "Consulte ses interventions" "HTTPS" {
            properties {
                "architecture.id" "rel-technician-mobile"
                "protocol" "HTTPS"
            }
        }

        portal -> api "Appelle l'API en clair" "HTTP" {
            properties {
                "architecture.id" "rel-portal-api"
                "protocol" "HTTP"
            }
        }

        mobile -> api "Appelle l'API" "HTTPS" {
            properties {
                "architecture.id" "rel-mobile-api"
                "protocol" "HTTPS"
            }
        }

        api -> database "Lit et écrit les interventions" "JDBC" {
            properties {
                "architecture.id" "rel-api-database"
                "protocol" "JDBC"
            }
        }

        api -> mapping "Demande un itinéraire" "HTTPS" {
            properties {
                "architecture.id" "rel-api-mapping"
                "protocol" "HTTPS"
            }
        }

        api -> notification "Publie une notification" "AMQP" {
            properties {
                "architecture.id" "rel-api-notification"
                "protocol" "AMQP"
            }
        }

        portal -> database "Accède directement à la base" "JDBC" {
            properties {
                "architecture.id" "rel-portal-database"
                "protocol" "JDBC"
            }
        }
    }

    views {
        systemContext interventions "SystemContext" {
            include *
            autolayout
        }
    }
}
