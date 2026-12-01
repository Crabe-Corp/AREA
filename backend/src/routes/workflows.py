from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from src.schemas.common import ErrorResponse, MessageResponse
from src.schemas.workflows import (
    ExecutionLogResponse,
    WorkflowCreateRequest,
    WorkflowResponse,
    WorkflowUpdateRequest,
)

router = APIRouter(
    prefix="/api/v1/workflows",
    tags=["Workflows (AREAs)"],
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        404: {"model": ErrorResponse, "description": "Workflow not found"},
        422: {"model": ErrorResponse, "description": "Workflow validation failed"},
    },
)


def _not_implemented() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Endpoint defined in OpenAPI contract; implementation pending.",
    )


@router.get(
    "",
    response_model=list[WorkflowResponse],
    summary="List user workflows (MVP-04)",
)
async def list_workflows() -> list[WorkflowResponse]:
    raise _not_implemented()


@router.post(
    "",
    response_model=WorkflowResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create and validate a new AREA workflow (MVP-04 / MVP-10)",
)
async def create_workflow(payload: WorkflowCreateRequest) -> WorkflowResponse:
    raise _not_implemented()


@router.get(
    "/{workflow_id}",
    response_model=WorkflowResponse,
    summary="Get workflow details",
)
async def get_workflow(workflow_id: UUID) -> WorkflowResponse:
    raise _not_implemented()


@router.patch(
    "/{workflow_id}",
    response_model=WorkflowResponse,
    summary="Update a workflow",
)
async def update_workflow(
    workflow_id: UUID,
    payload: WorkflowUpdateRequest,
) -> WorkflowResponse:
    raise _not_implemented()


@router.delete(
    "/{workflow_id}",
    response_model=MessageResponse,
    summary="Delete a workflow",
)
async def delete_workflow(workflow_id: UUID) -> MessageResponse:
    raise _not_implemented()


@router.post(
    "/{workflow_id}/toggle",
    response_model=WorkflowResponse,
    summary="Enable or disable a workflow (MVP-19)",
)
async def toggle_workflow(workflow_id: UUID) -> WorkflowResponse:
    raise _not_implemented()


@router.get(
    "/{workflow_id}/logs",
    response_model=list[ExecutionLogResponse],
    summary="Get execution logs for a workflow (MVP-17 / MVP-19)",
)
async def get_workflow_logs(workflow_id: UUID) -> list[ExecutionLogResponse]:
    raise _not_implemented()
