from collections.abc import Iterator
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from src.clients.connectors import ConnectorClient, ConnectorSettings, get_connector_client
from src.engine.policies import UserCredentialRecord
from src.engine.preflight import WorkflowPreflightService
from src.engine.registry import (
    BaseReaction,
    BaseService,
    BaseTrigger,
    ServiceRegistry,
    get_service_registry,
)
from src.engine.runner import WorkflowRunner
from src.main import app
from src.schemas.workflows import ReactionSpec, TriggerSpec, WorkflowCreateRequest


class _DummyTrigger(BaseTrigger):
    name = "ping_received"
    description = "Triggered when a dummy ping arrives"
    output_keys = frozenset({"message", "source"})
    required_params = frozenset({"channel"})
    trigger_types = ("poll",)
    sample_payload = {"message": "hello-ext", "source": "unit-test"}


class _DummyReaction(BaseReaction):
    name = "echo_back"
    description = "Echo back the interpolated message"
    output_keys = frozenset({"echoed"})
    required_params = frozenset({"text"})
    sample_output = {"echoed": "hello-ext"}

    async def execute(
        self,
        *,
        credentials: dict[str, Any],
        config: dict[str, Any],
        timeout_sec: float | None = None,
    ) -> dict[str, Any]:
        return {"echoed": str(config["text"]).upper()}


class _DummyService(BaseService):
    name = "dummy_ext"
    display_name = "Dummy Ext"
    auth_type = "none"
    execution_mode = "internal"
    triggers = (_DummyTrigger(),)
    reactions = (_DummyReaction(),)


class _NoopCredentialProvider:
    async def get_credentials(self, user_id: Any, service_name: str) -> UserCredentialRecord | None:
        return None


@pytest.fixture
def registered_dummy_service() -> Iterator[ServiceRegistry]:
    registry = get_service_registry()
    registry.register(_DummyService())
    try:
        yield registry
    finally:
        registry.unregister("dummy_ext")


def test_about_json_dynamically_reflects_registered_plugin(registered_dummy_service: ServiceRegistry) -> None:
    connector_client = ConnectorClient(
        settings=ConnectorSettings(discovery_timeout_sec=0.05),
        registry=registered_dummy_service,
    )
    app.dependency_overrides[get_connector_client] = lambda: connector_client
    try:
        with TestClient(app) as client:
            res = client.get("/about.json")
        assert res.status_code == 200
        services = {svc["name"]: svc for svc in res.json()["server"]["services"]}
        assert "dummy_ext" in services
        assert services["dummy_ext"]["actions"] == [
            {"name": "ping_received", "description": "Triggered when a dummy ping arrives"}
        ]
        assert services["dummy_ext"]["reactions"] == [
            {"name": "echo_back", "description": "Echo back the interpolated message"}
        ]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_workflow_engine_executes_pluggable_service_without_engine_changes(
    registered_dummy_service: ServiceRegistry,
) -> None:
    connector_client = ConnectorClient(registry=registered_dummy_service)
    creds = _NoopCredentialProvider()

    workflow = WorkflowCreateRequest(
        name="Dummy Ext Workflow",
        trigger=TriggerSpec(
            service="dummy_ext",
            action="ping_received",
            config={"channel": "general"},
        ),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="dummy_ext",
                reaction="echo_back",
                config={"text": "{{ trigger.message }}"},
            )
        ],
    )

    preflight = WorkflowPreflightService(connector_gateway=connector_client, credential_provider=creds)
    report = await preflight.run_preflight(user_id=uuid4(), workflow=workflow, verify_live=False)
    assert report.ok is True

    runner = WorkflowRunner(connector_gateway=connector_client, credential_provider=creds)
    run_res = await runner.execute(
        area_id=uuid4(),
        user_id=uuid4(),
        workflow=workflow,
        trigger_payload={"message": "mvp-ext", "source": "test"},
        dry_run=False,
    )
    assert run_res.status == "success"
    assert run_res.step_results[0].output == {"echoed": "MVP-EXT"}
