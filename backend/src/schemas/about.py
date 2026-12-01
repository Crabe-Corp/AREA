from pydantic import BaseModel, Field


class ActionItem(BaseModel):
    """Trigger action exposed by a service in /about.json."""

    name: str = Field(..., examples=["new_issue"])
    description: str = Field(..., examples=["Triggered when a new issue is opened"])


class ReactionItem(BaseModel):
    """Reaction exposed by a service in /about.json."""

    name: str = Field(..., examples=["send_message"])
    description: str = Field(..., examples=["Send a message to a channel"])


class ServiceItem(BaseModel):
    """Service entry in /about.json."""

    name: str = Field(..., examples=["github"])
    actions: list[ActionItem] = Field(default_factory=list)
    reactions: list[ReactionItem] = Field(default_factory=list)


class ClientInfo(BaseModel):
    """Client network metadata."""

    host: str = Field(..., examples=["127.0.0.1"])


class ServerInfo(BaseModel):
    """Server time and registered services."""

    current_time: int = Field(..., examples=[1796128000])
    services: list[ServiceItem] = Field(default_factory=list)


class AboutResponse(BaseModel):
    """AREA Service Discovery contract (/about.json)."""

    client: ClientInfo
    server: ServerInfo
