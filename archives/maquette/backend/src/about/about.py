import time
from typing import List
from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from src.services.services_functions import service_registry

router = APIRouter(tags=["Service Discovery"])

# ==============================================================================
# Modèles Pydantic pour la génération automatique de la doc OpenAPI / Swagger
# ==============================================================================


class ActionItem(BaseModel):
    name: str = Field(..., examples=["new_email_received"])
    description: str = Field(
        ...,
        examples=["Déclenché lors de la réception d’un nouvel e-mail sur Gmail"],
    )


class ReactionItem(BaseModel):
    name: str = Field(..., examples=["send_email"])
    description: str = Field(..., examples=["Envoyer un email via Gmail"])


class ServiceItem(BaseModel):
    name: str = Field(..., examples=["google"])
    actions: List[ActionItem] = []
    reactions: List[ReactionItem] = []


class ClientInfo(BaseModel):
    host: str = Field(..., examples=["127.0.0.1"])


class ServerInfo(BaseModel):
    current_time: int = Field(..., examples=[1700000000])
    services: List[ServiceItem]


class AboutResponse(BaseModel):
    client: ClientInfo
    server: ServerInfo


@router.get(
    "/about.json",
    response_model=AboutResponse,
    summary="Service Discovery Endpoint",
    description=(
        "Retourne la liste des services, actions et réactions supportés ainsi"
        " que l’heure serveur et l’IP cliente."
    ),
)
@router.get("/about", response_model=AboutResponse, include_in_schema=False)
def get_about(request: Request):
    client_ip = request.client.host if request.client else "127.0.0.1"
    if client_ip in ("::1", "localhost"):
        client_ip = "127.0.0.1"

    return {
        "client": {"host": client_ip},
        "server": {
            "current_time": int(time.time()),
            "services": service_registry.get_about_services(),
        },
    }
