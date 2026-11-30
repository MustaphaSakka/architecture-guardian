workspace "Gestion des Interventions" "Architecture de référence neutre pour Architecture Guardian" {
    model {
        client = person "Client" "Client demandant une intervention" {
            properties {
                "architecture.id" "person-client"
            }
        }

        planner = person "Agent de planification" "Planifie les interventions et les tournées" {
            properties {
                "architecture.id" "person-planner"
            }
        }

        technician = person "Technicien terrain" "Réalise les interventions sur le terrain" {
            properties {
                "architecture.id" "person-technician"
            }
        }

        interventions = softwareSystem "Système de gestion des interventions" "Gère le cycle de vie des interventions terrain" {
            properties {
                "architecture.id" "system-interventions"
            }

            portal = container "Portail de gestion" "Interface web de planification et de suivi" "Vue.js 3" {
                tags "frontend"
                properties {
                    "architecture.id" "container-portal"
                }
            }

            mobile = container "Application mobile terrain" "Application utilisée par les techniciens" "Flutter" {
                tags "frontend,mobile"
                properties {
                    "architecture.id" "container-mobile"
                }
            }

            api = container "API de gestion des interventions" "API métier et orchestration" "Python 3.13 / FastAPI" {
                tags "api,backend"
                properties {
                    "architecture.id" "container-api"
                    "security.authentication" "OIDC"
                }

                interventionComponent = component "Gestion des interventions" "Cycle de vie et affectation" "Python" {
                    properties {
                        "architecture.id" "component-interventions"
                    }
                }

                planningComponent = component "Planification" "Calcul et optimisation des tournées" "Python" {
                    properties {
                        "architecture.id" "component-planning"
                    }
                }

                authComponent = component "Authentification" "Validation des identités et des droits" "Python" {
                    properties {
                        "architecture.id" "component-auth"
                    }
                }
            }

            database = container "Base de données" "Stockage des interventions et des affectations" "PostgreSQL 16" {
                tags "database"
                properties {
                    "architecture.id" "container-database"
                }
            }

            mapping = container "Service cartographique" "Calcul d'itinéraires et géocodage" "Node.js" {
                tags "service"
                properties {
                    "architecture.id" "container-mapping"
                }
            }

            notification = container "Service de notification" "Notifications aux clients et techniciens" "Python" {
                tags "service"
                properties {
                    "architecture.id" "container-notification"
                }
            }
        }

        planningSystem = softwareSystem "Système de planification externe" "Référentiel de planification existant" {
            tags "external-system"
            properties {
                "architecture.id" "system-planning-external"
            }
        }

        mapProvider = softwareSystem "Fournisseur cartographique" "Fournit les données cartographiques" {
            tags "external-system"
            properties {
                "architecture.id" "system-map-provider"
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

        technician -> mobile "Consulte et clôture ses interventions" "HTTPS" {
            properties {
                "architecture.id" "rel-technician-mobile"
                "protocol" "HTTPS"
            }
        }

        portal -> api "Appelle l'API métier" "HTTPS" {
            properties {
                "architecture.id" "rel-portal-api"
                "protocol" "HTTPS"
            }
        }

        mobile -> api "Appelle l'API métier" "HTTPS" {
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

        api -> notification "Publie un événement de notification" "AMQP" {
            properties {
                "architecture.id" "rel-api-notification"
                "protocol" "AMQP"
            }
        }

        api -> planningSystem "Synchronise les créneaux planifiés" "HTTPS" {
            properties {
                "architecture.id" "rel-api-planning"
                "protocol" "HTTPS"
            }
        }

        mapping -> mapProvider "Récupère les données cartographiques" "HTTPS" {
            properties {
                "architecture.id" "rel-mapping-map-provider"
                "protocol" "HTTPS"
            }
        }

        interventionComponent -> planningComponent "Déclenche la planification" "In-process" {
            properties {
                "architecture.id" "rel-component-planning"
                "protocol" "IN_PROCESS"
            }
        }

        interventionComponent -> authComponent "Vérifie les autorisations" "In-process" {
            properties {
                "architecture.id" "rel-component-auth"
                "protocol" "IN_PROCESS"
            }
        }

        deploymentEnvironment "Production" {
            deploymentNode "Application Server" "Serveur applicatif" "Ubuntu 24.04" {
                containerInstance api
            }
            deploymentNode "Database Server" "Serveur de base de données" "Ubuntu 24.04" {
                containerInstance database
            }
            deploymentNode "Integration Server" "Serveur des services d'intégration" "Ubuntu 24.04" {
                containerInstance mapping
                containerInstance notification
            }
        }
    }

    views {
        systemContext interventions "SystemContext" {
            include *
            autolayout
        }

        container interventions "Containers" {
            include *
            autolayout
        }

        component api "Components" {
            include *
            autolayout
        }

        deployment interventions "Production" "Deployment" {
            include *
            autolayout
        }
    }
}
