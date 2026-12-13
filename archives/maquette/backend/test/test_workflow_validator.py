import sys
from pathlib import Path
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.engine.workflow_validator import WorkflowValidator
from src.main import app

client = TestClient(app)


def test_reject_workflow_without_trigger():
    """Doit rejeter un workflow sans trigger initial."""
    validator = WorkflowValidator()
    report = validator.validate({"name": "No Trigger Workflow"})

    assert report["valid"] is False
    assert any("trigger initial" in err for err in report["errors"])


def test_reject_unknown_service_or_action():
    """Doit rejeter un trigger avec un service ou une action absente du registre."""
    validator = WorkflowValidator()
    report = validator.validate(
        {
            "name": "Unknown Service Workflow",
            "trigger": {"service": "fake_service", "action": "fake_action"},
        }
    )

    assert report["valid"] is False
    assert any("introuvable pour le service 'fake_service'" in err for err in report["errors"])


def test_reject_undeclared_variable_in_reaction():
    """Doit rejeter à la sauvegarde une référence à une clé non déclarée par le trigger."""
    validator = WorkflowValidator()
    report = validator.validate(
        {
            "name": "Invalid Variable Ref",
            "trigger": {
                "service": "google",
                "action": "new_email_received",  # Sorties : from, subject, body
            },
            "linear_reactions": [
                {
                    "id": "node_1",
                    "service": "discord",
                    "reaction": "send_channel_message",
                    "parameters": {
                        "channel_id": "123",
                        "content": "Message: {{ trigger.undeclared_key }}",
                    },
                }
            ],
        }
    )

    assert report["valid"] is False
    assert any("La clé 'undeclared_key' n'est pas déclarée" in err for err in report["errors"])


def test_accept_valid_workflow_with_condition_and_two_branches():
    """Doit accepter un workflow complet conforme (trigger, linéaire, 1 condition, 2 branches)."""
    validator = WorkflowValidator()
    report = validator.validate(
        {
            "name": "Valid Workflow",
            "trigger": {"service": "google", "action": "new_email_received"},
            "linear_reactions": [
                {
                    "id": "node_1",
                    "service": "discord",
                    "reaction": "send_channel_message",
                    "parameters": {
                        "channel_id": "general",
                        "content": "Email de {{ trigger.from }} : {{ trigger.subject }}",
                    },
                }
            ],
            "condition_node": {
                "id": "cond_1",
                "condition": {
                    "left_operand": "{{ trigger.subject }}",
                    "operator": "contains",
                    "right_operand": "Urgent",
                },
                "then_reactions": [
                    {
                        "id": "node_then_teams",
                        "service": "microsoft",
                        "reaction": "send_teams_message",
                        "parameters": {
                            "webhook_url": "https://webhook.teams",
                            "message": "Alerte: {{ trigger.subject }}",
                        },
                    }
                ],
                "else_reactions": [
                    {
                        "id": "node_else_discord",
                        "service": "discord",
                        "reaction": "send_channel_message",
                        "parameters": {
                            "channel_id": "archive",
                            "content": "Archive: {{ trigger.subject }}",
                        },
                    }
                ],
            },
        }
    )

    assert report["valid"] is True
    assert report["errors"] == []


def test_api_workflows_rejects_invalid_and_executes_demo():
    """Vérifie les endpoints REST /api/workflows (rejet 400 sur clé inconnue + exécution démo 4 REActions)."""
    # 1. Rejet 400 à la sauvegarde si variable inexistante
    bad_response = client.post(
        "/api/workflows",
        json={
            "name": "Workflow Invalide",
            "trigger": {"service": "google", "action": "new_email_received"},
            "linear_reactions": [
                {
                    "id": "n1",
                    "service": "discord",
                    "reaction": "send_channel_message",
                    "parameters": {"content": "{{ trigger.cle_inconnue }}"},
                }
            ],
        },
    )
    assert bad_response.status_code == 400

    # 2. Exécution du workflow de démo préchargé (4 REActions)
    exec_response = client.post(
        "/api/workflows/demo-workflow-4-reactions/execute",
        json={
            "payload": {
                "from": "lucas@epitech.eu",
                "subject": "Urgent: Soutenance Milestone 1",
                "body": "Tout est prêt.",
            }
        },
    )
    assert exec_response.status_code == 200
    data = exec_response.json()
    assert data["success"] is True
    assert data["total_steps_executed"] == 4
    assert data["condition_evaluated"]["result"] is True
