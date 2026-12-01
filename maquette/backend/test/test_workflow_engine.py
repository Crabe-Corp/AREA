import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.engine.workflow_engine import WorkflowEngine


def test_workflow_engine_matching_and_execution():
    """Vérifie que l'Engine sait :

    1. Identifier le bon workflow selon le trigger reçu (Dispatcher)
    2. Remplacer dynamiquement les variables {{ trigger.cle }}
    3. Exécuter les réactions prévues
    """
    demo_workflows = [
        {
            "name": "Notification Mail Urgent",
            "trigger": {
                "service": "google",
                "action": "new_email_received",
                "parameters": {"from": "lucas@epitech.eu"},
            },
            "linear_reactions": [
                {
                    "service": "discord",
                    "reaction": "send_channel_message",
                    "parameters": {
                        "content": (
                            "Alerte de {{ trigger.from }} : {{ trigger.subject"
                            " }}"
                        )
                    },
                }
            ],
        }
    ]

    engine = WorkflowEngine(workflows=demo_workflows)

    incoming_event = {
        "service": "google",
        "action": "new_email_received",
        "from": "lucas@epitech.eu",
        "subject": "Urgent: Soutenance J+7",
    }

    result = engine.run(incoming_event)

    assert result["success"] is True
    assert result["workflow_name"] == "Notification Mail Urgent"
    assert result["total_steps_executed"] == 1
    assert len(result["logs"]) == 1
    assert (
        "Alerte de lucas@epitech.eu : Urgent: Soutenance J+7"
        in result["logs"][0]
    )


def test_workflow_engine_unmatched_event():
    """Vérifie que l'Engine gère proprement un événement pour lequel aucun workflow n'est enregistré."""
    engine = WorkflowEngine(workflows=[])

    unmatched_event = {"service": "github", "action": "new_issue_opened"}

    result = engine.run(unmatched_event)

    assert result["success"] is False
    assert "Aucun workflow ne correspond" in result["message"]


def test_workflow_engine_if_branch_with_4_reactions():
    """Vérifie l'exécution de la branche IF (THEN) avec démo ≥ 4 REActions au total."""
    demo_workflows = [
        {
            "name": "Workflow Démo ≥ 4 REActions",
            "trigger": {
                "service": "google",
                "action": "new_email_received",
            },
            # 1 réaction linéaire
            "linear_reactions": [
                {
                    "id": "step_1_discord",
                    "service": "discord",
                    "reaction": "send_channel_message",
                    "parameters": {
                        "channel_id": "ops-feed",
                        "content": "Nouveau message de {{ trigger.from }}",
                    },
                }
            ],
            # 1 condition non imbriquée avec 2 branches terminales sans fusion
            "condition_node": {
                "id": "cond_urgent",
                "condition": {
                    "left_operand": "{{ trigger.subject }}",
                    "operator": "contains",
                    "right_operand": "Urgent",
                },
                # 3 réactions dans la branche VRAI -> Total = 1 + 3 = 4 REActions !
                "then_reactions": [
                    {
                        "id": "step_2_teams",
                        "service": "microsoft",
                        "reaction": "send_teams_message",
                        "parameters": {
                            "message": "Alerte immédiate : {{ trigger.subject }}"
                        },
                    },
                    {
                        "id": "step_3_calendar",
                        "service": "google",
                        "reaction": "create_calendar_event",
                        "parameters": {
                            "title": "Revue de crise : {{ trigger.subject }}",
                            "start_time": "2026-11-24T19:00:00Z",
                        },
                    },
                    {
                        "id": "step_4_notion",
                        "service": "notion",
                        "reaction": "create_page",
                        "parameters": {
                            "title": "Tâche prioritaire : {{ trigger.subject }}"
                        },
                    },
                ],
                "else_reactions": [
                    {
                        "id": "step_else_discord",
                        "service": "discord",
                        "reaction": "send_channel_message",
                        "parameters": {
                            "content": "Archivé : {{ trigger.subject }}"
                        },
                    }
                ],
            },
        }
    ]

    engine = WorkflowEngine(workflows=demo_workflows)

    urgent_event = {
        "service": "google",
        "action": "new_email_received",
        "from": "cto@company.com",
        "subject": "Urgent: Serveur en surchauffe",
    }

    result = engine.run(urgent_event)

    assert result["success"] is True
    assert result["condition_evaluated"]["result"] is True
    # 1 linéaire + 3 dans THEN = 4 réactions exécutées
    assert result["total_steps_executed"] == 4
    executed_ids = [step["id"] for step in result["steps"]]
    assert executed_ids == [
        "step_1_discord",
        "step_2_teams",
        "step_3_calendar",
        "step_4_notion",
    ]
    assert (
        result["steps"][3]["input_resolved"]["title"]
        == "Tâche prioritaire : Urgent: Serveur en surchauffe"
    )


def test_workflow_engine_else_branch():
    """Vérifie que la branche ELSE s'exécute quand la condition est FAUSSE."""
    demo_workflows = [
        {
            "name": "Workflow Branching Test",
            "trigger": {
                "service": "google",
                "action": "new_email_received",
            },
            "condition_node": {
                "id": "cond_urgent",
                "condition": {
                    "left_operand": "{{ trigger.subject }}",
                    "operator": "contains",
                    "right_operand": "Urgent",
                },
                "then_reactions": [
                    {
                        "id": "node_then",
                        "service": "discord",
                        "reaction": "send_channel_message",
                        "parameters": {"content": "Alerte urgente"},
                    }
                ],
                "else_reactions": [
                    {
                        "id": "node_else",
                        "service": "discord",
                        "reaction": "send_channel_message",
                        "parameters": {
                            "content": "Standard: {{ trigger.subject }}"
                        },
                    }
                ],
            },
        }
    ]

    engine = WorkflowEngine(workflows=demo_workflows)

    standard_event = {
        "service": "google",
        "action": "new_email_received",
        "from": "newsletter@news.com",
        "subject": "Newsletter mensuelle Novembre",
    }

    result = engine.run(standard_event)

    assert result["success"] is True
    assert result["condition_evaluated"]["result"] is False
    assert result["total_steps_executed"] == 1
    assert result["steps"][0]["id"] == "node_else"
    assert (
        result["steps"][0]["input_resolved"]["content"]
        == "Standard: Newsletter mensuelle Novembre"
    )
