# src/workflows/workflows.py
from typing import Any, Literal, Optional
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from src.engine.interpolator import InterpolationError
from src.engine.workflow_engine import WorkflowEngine
from src.engine.workflow_validator import WorkflowValidationError, WorkflowValidator

router = APIRouter(prefix="/api/workflows", tags=["Workflows"])

# ==============================================================================
# Modèles Pydantic (Validation DTO + Génération automatique OpenAPI v3)
# ==============================================================================


class TriggerSchema(BaseModel):
    service: str = Field(..., examples=["google"])
    action: str = Field(..., examples=["new_email_received"])
    parameters: Optional[dict[str, Any]] = Field(default=None, examples=[{"filter_label": "INBOX"}])


class ReactionNodeSchema(BaseModel):
    id: str = Field(..., examples=["node_1"])
    service: str = Field(..., examples=["discord"])
    reaction: str = Field(..., examples=["send_channel_message"])
    parameters: dict[str, Any] = Field(
        ...,
        examples=[{"channel_id": "12345", "content": "Nouveau mail de {{ trigger.from }}"}],
    )


class ConditionSchema(BaseModel):
    left_operand: str = Field(..., examples=["{{ trigger.subject }}"])
    operator: Literal[
        "equals",
        "not_equals",
        "contains",
        "not_contains",
        "greater_than",
        "less_than",
        "is_empty",
        "is_not_empty",
    ] = Field(..., examples=["contains"])
    right_operand: Optional[Any] = Field(default=None, examples=["Urgent"])


class ConditionNodeSchema(BaseModel):
    id: str = Field(..., examples=["cond_1"])
    condition: ConditionSchema
    then_reactions: list[ReactionNodeSchema]
    else_reactions: Optional[list[ReactionNodeSchema]] = None


class CreateWorkflowSchema(BaseModel):
    name: str = Field(..., examples=["Alerte E-mail Urgent"])
    description: Optional[str] = Field(default=None)
    trigger: TriggerSchema
    linear_reactions: Optional[list[ReactionNodeSchema]] = None
    condition_node: Optional[ConditionNodeSchema] = None


class ExecuteWorkflowSchema(BaseModel):
    payload: dict[str, Any] = Field(
        ...,
        examples=[
            {
                "service": "google",
                "action": "new_email_received",
                "from": "lucas@epitech.eu",
                "subject": "Urgent: Soutenance Milestone 1",
                "body": "Validation du POC FastAPI.",
            }
        ],
    )


# ==============================================================================
# Stockage en mémoire (POC) + Workflow de démo ≥ 4 REActions préchargé
# ==============================================================================

validator = WorkflowValidator()

WORKFLOWS_STORE: dict[str, dict] = {
    "demo-workflow-4-reactions": {
        "id": "demo-workflow-4-reactions",
        "name": "Alerte E-mail & Dispatch Multi-Services (≥ 4 REActions)",
        "description": "Déclencheur Gmail -> Si contient 'Urgent' -> Discord + Teams + Calendar + Notion",
        "trigger": {
            "service": "google",
            "action": "new_email_received",
        },
        "linear_reactions": [
            {
                "id": "node_1",
                "service": "discord",
                "reaction": "send_channel_message",
                "parameters": {
                    "channel_id": "general-alerts",
                    "content": 'Nouveau message reçu de {{ trigger.from }} : "{{ trigger.subject }}"',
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
                    "id": "node_2_teams",
                    "service": "microsoft",
                    "reaction": "send_teams_message",
                    "parameters": {
                        "webhook_url": "https://outlook.office.com/webhook/urgent",
                        "message": "ALERTE URGENTE : {{ trigger.subject }} par {{ trigger.from }}",
                    },
                },
                {
                    "id": "node_3_calendar",
                    "service": "google",
                    "reaction": "create_calendar_event",
                    "parameters": {
                        "title": "Revue urgente : {{ trigger.subject }}",
                        "start_time": "2026-11-24T18:00:00Z",
                    },
                },
                {
                    "id": "node_4_notion",
                    "service": "notion",
                    "reaction": "create_page",
                    "parameters": {
                        "parent_id": "421e0947-4cd7-8107-9894-c71fd85d697f",
                        "title": "Action Requise : {{ trigger.subject }}",
                    },
                },
            ],
            "else_reactions": [
                {
                    "id": "node_else_discord",
                    "service": "discord",
                    "reaction": "send_channel_message",
                    "parameters": {
                        "channel_id": "daily-digest",
                        "content": "Message standard archivé : {{ trigger.subject }}",
                    },
                }
            ],
        },
    }
}


# ==============================================================================
# Routes REST /api/workflows
# ==============================================================================


@router.get("", summary="Lister tous les workflows enregistrés")
def list_workflows():
    return list(WORKFLOWS_STORE.values())


@router.get("/{workflow_id}", summary="Récupérer un workflow par son ID")
def get_workflow(workflow_id: str):
    wf = WORKFLOWS_STORE.get(workflow_id)
    if not wf:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workflow '{workflow_id}' introuvable.",
        )
    return wf


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Créer et valider structurellement un workflow",
)
def create_workflow(body: CreateWorkflowSchema):
    wf_dict = body.model_dump()
    try:
        validator.assert_valid(wf_dict)
    except WorkflowValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": "Validation structurelle du workflow échouée",
                "errors": exc.errors,
            },
        ) from exc

    wf_id = f"wf_{len(WORKFLOWS_STORE) + 1}"
    wf_dict["id"] = wf_id
    WORKFLOWS_STORE[wf_id] = wf_dict
    return {
        "id": wf_id,
        "message": "Workflow validé et enregistré avec succès.",
        "workflow": wf_dict,
    }


@router.post(
    "/{workflow_id}/execute",
    summary="Déclencher l'exécution d'un workflow avec un payload initial",
)
def execute_workflow(workflow_id: str, body: ExecuteWorkflowSchema):
    wf = WORKFLOWS_STORE.get(workflow_id)
    if not wf:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workflow '{workflow_id}' introuvable.",
        )

    # S'assurer que service/action du trigger sont présents dans le payload si omis
    payload = {
        "service": wf["trigger"]["service"],
        "action": wf["trigger"]["action"],
        **body.payload,
    }

    engine = WorkflowEngine(workflows=[wf])
    try:
        return engine.run(payload)
    except (InterpolationError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
