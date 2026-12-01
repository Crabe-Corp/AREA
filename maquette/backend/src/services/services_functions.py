# src/services/services_functions.py
"""Catalogue (Registre) des services proposés par le serveur AREA.

Rôle :
- Stocke la liste officielle des services supportés par l'application
  (Google, GitHub, Discord, Microsoft, Notion), leurs Actions (triggers),
  leurs REActions, leurs paramètres d'entrée et leurs clés de sortie (outputs).
- Ne stocke PAS les workflows des utilisateurs (qui seront en base de données).
- Utilisé par :
    1. /about.json (Service Discovery dynamique)
    2. Le validateur structurel de workflows (vérification des services et clés)
"""

from typing import Optional


class ServiceRegistry:
    def __init__(self):
        self._services: dict[str, dict] = {}
        self._register_default_services()

    def register_service(self, service: dict) -> None:
        """Enregistre un service dans le catalogue du serveur."""
        self._services[service["name"]] = service

    def get_service(self, name: str) -> Optional[dict]:
        """Retourne la définition d'un service par son nom (ou None)."""
        return self._services.get(name)

    def get_all_services(self) -> list[dict]:
        """Retourne la liste de tous les services disponibles."""
        return list(self._services.values())

    def find_action(self, service_name: str, action_name: str) -> Optional[dict]:
        """Cherche une Action (trigger) précise dans un service donné."""
        service = self.get_service(service_name)
        if not service:
            return None
        for action in service.get("actions", []):
            if action["name"] == action_name:
                return action
        return None

    def find_reaction(
        self, service_name: str, reaction_name: str
    ) -> Optional[dict]:
        """Cherche une REAction précise dans un service donné."""
        service = self.get_service(service_name)
        if not service:
            return None
        for reaction in service.get("reactions", []):
            if reaction["name"] == reaction_name:
                return reaction
        return None

    def get_about_services(self) -> list[dict]:
        """Formate le catalogue pour l'endpoint standard /about.json."""
        return [
            {
                "name": svc["name"],
                "actions": [
                    {"name": a["name"], "description": a["description"]}
                    for a in svc.get("actions", [])
                ],
                "reactions": [
                    {"name": r["name"], "description": r["description"]}
                    for r in svc.get("reactions", [])
                ],
            }
            for svc in self.get_all_services()
        ]

    def _register_default_services(self) -> None:
        # 1. Google Workspace
        self.register_service(
            {
                "name": "google",
                "description": "Google Workspace (Gmail, Drive, Calendar)",
                "actions": [
                    {
                        "name": "new_email_received",
                        "description": (
                            "Déclenché lors de la réception d’un nouvel e-mail"
                            " sur Gmail"
                        ),
                        "parameters": [
                            {
                                "name": "filter_label",
                                "description": "Label optionnel",
                                "type": "string",
                                "required": False,
                            }
                        ],
                        "outputs": [
                            {
                                "key": "from",
                                "description": "Expéditeur",
                                "type": "string",
                                "example": "alice@example.com",
                            },
                            {
                                "key": "subject",
                                "description": "Objet du mail",
                                "type": "string",
                                "example": "Urgent: Issue #42",
                            },
                            {
                                "key": "body",
                                "description": "Corps du message",
                                "type": "string",
                                "example": "Bonjour, voici le rapport.",
                            },
                        ],
                    }
                ],
                "reactions": [
                    {
                        "name": "send_email",
                        "description": "Envoyer un email via Gmail",
                        "parameters": [
                            {
                                "name": "to",
                                "description": "Destinataire",
                                "type": "string",
                                "required": True,
                            },
                            {
                                "name": "subject",
                                "description": "Objet",
                                "type": "string",
                                "required": True,
                            },
                            {
                                "name": "body",
                                "description": "Corps du message",
                                "type": "string",
                                "required": True,
                            },
                        ],
                        "outputs": [],
                    },
                    {
                        "name": "create_calendar_event",
                        "description": (
                            "Créer un événement dans Google Calendar"
                        ),
                        "parameters": [
                            {
                                "name": "title",
                                "description": "Titre de l’événement",
                                "type": "string",
                                "required": True,
                            },
                            {
                                "name": "start_time",
                                "description": "Heure de début (ISO)",
                                "type": "string",
                                "required": True,
                            },
                        ],
                        "outputs": [
                            {
                                "key": "event_id",
                                "description": "ID de l'événement créé",
                                "type": "string",
                            }
                        ],
                    },
                ],
            }
        )

        # 2. GitHub
        self.register_service(
            {
                "name": "github",
                "description": "GitHub Service (Issues, Pull Requests, Commits)",
                "actions": [
                    {
                        "name": "new_issue_opened",
                        "description": (
                            "Déclenché quand une nouvelle issue est ouverte"
                        ),
                        "parameters": [
                            {
                                "name": "repo",
                                "description": "Dépôt (owner/repo)",
                                "type": "string",
                                "required": True,
                            }
                        ],
                        "outputs": [
                            {
                                "key": "issue_id",
                                "description": "Numéro de l’issue",
                                "type": "number",
                                "example": 101,
                            },
                            {
                                "key": "title",
                                "description": "Titre de l’issue",
                                "type": "string",
                                "example": "Bug login",
                            },
                            {
                                "key": "author",
                                "description": "Auteur",
                                "type": "string",
                                "example": "octocat",
                            },
                            {
                                "key": "url",
                                "description": "URL GitHub",
                                "type": "string",
                                "example": (
                                    "https://github.com/org/repo/issues/101"
                                ),
                            },
                        ],
                    }
                ],
                "reactions": [
                    {
                        "name": "create_issue_comment",
                        "description": "Ajouter un commentaire sur une issue",
                        "parameters": [
                            {
                                "name": "repo",
                                "description": "Dépôt",
                                "type": "string",
                                "required": True,
                            },
                            {
                                "name": "issue_id",
                                "description": "ID de l’issue",
                                "type": "string",
                                "required": True,
                            },
                            {
                                "name": "comment",
                                "description": "Texte du commentaire",
                                "type": "string",
                                "required": True,
                            },
                        ],
                        "outputs": [],
                    }
                ],
            }
        )

        # 3. Discord
        self.register_service(
            {
                "name": "discord",
                "description": "Discord Notification & Messaging",
                "actions": [],
                "reactions": [
                    {
                        "name": "send_channel_message",
                        "description": (
                            "Poster un message dans un canal Discord"
                        ),
                        "parameters": [
                            {
                                "name": "channel_id",
                                "description": "ID du canal Discord",
                                "type": "string",
                                "required": True,
                            },
                            {
                                "name": "content",
                                "description": "Texte du message",
                                "type": "string",
                                "required": True,
                            },
                        ],
                        "outputs": [],
                    }
                ],
            }
        )

        # 4. Microsoft Suite
        self.register_service(
            {
                "name": "microsoft",
                "description": "Microsoft 365 (Outlook, Teams)",
                "actions": [],
                "reactions": [
                    {
                        "name": "send_teams_message",
                        "description": "Envoyer une notification Teams",
                        "parameters": [
                            {
                                "name": "webhook_url",
                                "description": "URL du Webhook Teams",
                                "type": "string",
                                "required": True,
                            },
                            {
                                "name": "message",
                                "description": "Message à diffuser",
                                "type": "string",
                                "required": True,
                            },
                        ],
                        "outputs": [],
                    }
                ],
            }
        )

        # 5. Notion
        self.register_service(
            {
                "name": "notion",
                "description": "Notion Workspace",
                "actions": [
                    {
                        "name": "new_database_row",
                        "description": (
                            "Déclenché quand une nouvelle ligne est insérée"
                            " dans une base Notion"
                        ),
                        "parameters": [
                            {
                                "name": "database_id",
                                "description": "ID de la base de données",
                                "type": "string",
                                "required": True,
                            }
                        ],
                        "outputs": [
                            {
                                "key": "page_id",
                                "description": "ID de la page créée",
                                "type": "string",
                                "example": "421e0947...",
                            },
                            {
                                "key": "page_title",
                                "description": "Titre de la page",
                                "type": "string",
                                "example": "Nouvelle tâche",
                            },
                        ],
                    }
                ],
                "reactions": [
                    {
                        "name": "create_page",
                        "description": "Créer une page ou ligne dans Notion",
                        "parameters": [
                            {
                                "name": "parent_id",
                                "description": "ID de la base parente",
                                "type": "string",
                                "required": True,
                            },
                            {
                                "name": "title",
                                "description": "Titre de la page",
                                "type": "string",
                                "required": True,
                            },
                        ],
                        "outputs": [],
                    }
                ],
            }
        )


# Instance partagée utilisable directement dans about.py et le validateur
service_registry = ServiceRegistry()
