import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from pydantic import SecretStr

from src.clients.connectors import ConnectorClientError
from src.engine.policies import UserCredentialRecord
from src.engine.preflight import WorkflowPreflightService
from src.schemas.workflows import ConditionSpec, ReactionSpec, TriggerSpec, WorkflowCreateRequest


class FakeConnectorGateway:
    """In-memory IConnectorGateway fake for deterministic preflight testing."""

    def __init__(
        self,
        *,
        health: dict[str, bool] | None = None,
        verify_responses: dict[str, dict[str, Any] | Exception] | None = None,
    ) -> None:
        self._health = health or {}
        self._verify_responses = verify_responses or {}
        self.health_calls: list[str] = []
        self.verify_calls: list[str] = []

    async def check_health(self, service_name: str) -> bool:
        self.health_calls.append(service_name)
        return self._health.get(service_name, True)

    async def fetch_manifest(self, service_name: str) -> dict[str, Any] | None:
        return {"name": service_name, "actions": [], "reactions": []}

    async def verify_credentials(self, service_name: str, credentials: dict[str, Any]) -> dict[str, Any]:
        self.verify_calls.append(service_name)
        outcome = self._verify_responses.get(service_name, {"valid": True})
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    async def execute_reaction(
        self,
        service_name: str,
        reaction_name: str,
        credentials: dict[str, Any],
        config: dict[str, Any],
        timeout_sec: float | None = None,
    ) -> dict[str, Any]:
        return {}


class FakeCredentialProvider:
    """In-memory ICredentialProvider fake tracking credential lookups."""

    def __init__(self, records: dict[str, UserCredentialRecord] | None = None) -> None:
        self._records = records or {}
        self.requested_services: list[str] = []

    async def get_credentials(self, user_id: UUID, service_name: str) -> UserCredentialRecord | None:
        self.requested_services.append(service_name)
        return self._records.get(service_name)


def _valid_github_to_discord_workflow() -> WorkflowCreateRequest:
    return WorkflowCreateRequest(
        name="GitHub PR -> Discord",
        trigger=TriggerSpec(
            service="github",
            action="pull_request_opened",
            config={"owner": "Crabe-Corp", "repo": "AREA"},
        ),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="discord",
                reaction="send_message",
                config={
                    "channel_id": "123456789012345678",
                    "content": "PR #{{ trigger.number }}: {{ trigger.title }}",
                },
            )
        ],
    )


def _valid_creds(
    github_scopes: list[str] | None = None,
    github_token: str = "ghp_super_secret_token_98765",
    discord_token: str = "discord_bot_secret_token_54321",
) -> dict[str, UserCredentialRecord]:
    return {
        "github": UserCredentialRecord(
            service="github",
            credentials={"access_token": SecretStr(github_token)},
            scopes=github_scopes if github_scopes is not None else ["repo", "read:user"],
        ),
        "discord": UserCredentialRecord(
            service="discord",
            credentials={"bot_token": SecretStr(discord_token)},
        ),
    }


def test_preflight_happy_path_all_layers_pass() -> None:
    gateway = FakeConnectorGateway(
        health={"github": True, "discord": True},
        verify_responses={
            "github": {"valid": True, "scopes": ["repo", "read:user"]},
            "discord": {"valid": True},
        },
    )
    creds = FakeCredentialProvider(_valid_creds())
    service = WorkflowPreflightService(gateway, creds)

    report = asyncio.run(
        service.run_preflight(user_id=uuid4(), workflow=_valid_github_to_discord_workflow(), verify_live=True)
    )

    assert report.ok is True
    assert report.blocking_errors == []
    assert report.warnings == []
    check_names = {check.name for check in report.checks}
    assert {"structure_validation", "catalog_validation", "interpolation_validation"} <= check_names
    assert {"health:github", "health:discord", "credentials:github", "credentials:discord"} <= check_names
    assert all(check.ok for check in report.checks)


def test_preflight_layer1_structure_duplicate_and_reserved_node_ids() -> None:
    wf = WorkflowCreateRequest(
        name="Bad IDs",
        trigger=TriggerSpec(
            service="github",
            action="pull_request_opened",
            config={"owner": "Crabe-Corp", "repo": "AREA"},
        ),
        reactions=[
            ReactionSpec(
                id="trigger",
                service="discord",
                reaction="send_message",
                config={"channel_id": "123456789012345678", "content": "hi"},
            ),
            ReactionSpec(
                id="dup_node",
                service="discord",
                reaction="send_message",
                config={"channel_id": "123456789012345678", "content": "hi"},
            ),
        ],
        condition=ConditionSpec(
            field="trigger.branch",
            operator="eq",
            value="main",
            then_reactions=[
                ReactionSpec(
                    id="dup_node",
                    service="discord",
                    reaction="send_message",
                    config={"channel_id": "123456789012345678", "content": "hi"},
                )
            ],
        ),
    )
    service = WorkflowPreflightService(FakeConnectorGateway(), FakeCredentialProvider())

    report = asyncio.run(service.run_preflight(user_id=uuid4(), workflow=wf, verify_live=False))

    assert report.ok is False
    codes = [err.code for err in report.blocking_errors]
    assert codes.count("INVALID_STRUCTURE") >= 2
    structure_check = next(c for c in report.checks if c.layer == "structure")
    assert structure_check.ok is False


def test_preflight_layer2_static_params_and_formats() -> None:
    wf = WorkflowCreateRequest(
        name="Bad Params",
        trigger=TriggerSpec(
            service="github",
            action="pull_request_opened",
            config={"owner": "../bad", "repo": ""},
        ),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="discord",
                reaction="send_message",
                config={"channel_id": "not-a-snowflake", "content": "hello"},
            )
        ],
    )
    service = WorkflowPreflightService(FakeConnectorGateway(), FakeCredentialProvider())

    report = asyncio.run(service.run_preflight(user_id=uuid4(), workflow=wf, verify_live=False))

    assert report.ok is False
    codes = {err.code for err in report.blocking_errors}
    assert "MISSING_REQUIRED_PARAM" in codes
    assert "INVALID_PARAM_FORMAT" in codes
    catalog_check = next(c for c in report.checks if c.layer == "catalog")
    assert catalog_check.ok is False


def test_preflight_layer3_ssti_and_unknown_placeholder() -> None:
    wf = WorkflowCreateRequest(
        name="SSTI attempt",
        trigger=TriggerSpec(
            service="github",
            action="pull_request_opened",
            config={"owner": "Crabe-Corp", "repo": "AREA"},
        ),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="discord",
                reaction="send_message",
                config={
                    "channel_id": "123456789012345678",
                    "content": "{{ __class__.__mro__ }} and {{ trigger.nonexistent_field }}",
                },
            )
        ],
    )
    service = WorkflowPreflightService(FakeConnectorGateway(), FakeCredentialProvider())

    report = asyncio.run(service.run_preflight(user_id=uuid4(), workflow=wf, verify_live=False))

    assert report.ok is False
    codes = {err.code for err in report.blocking_errors}
    assert "FORBIDDEN_EXPRESSION" in codes
    assert "UNKNOWN_PLACEHOLDER_KEY" in codes
    interp_check = next(c for c in report.checks if c.layer == "interpolation")
    assert interp_check.ok is False


def test_preflight_layer4_health_down_blocks_and_skips_verify_for_down_service() -> None:
    gateway = FakeConnectorGateway(
        health={"github": False, "discord": True},
        verify_responses={"discord": {"valid": True}},
    )
    creds = FakeCredentialProvider(_valid_creds())
    service = WorkflowPreflightService(gateway, creds)

    report = asyncio.run(
        service.run_preflight(user_id=uuid4(), workflow=_valid_github_to_discord_workflow(), verify_live=True)
    )

    assert report.ok is False
    unavailable = [e for e in report.blocking_errors if e.code == "SERVICE_UNAVAILABLE"]
    assert len(unavailable) == 1
    assert unavailable[0].layer == "health"
    assert unavailable[0].service == "github"
    assert unavailable[0].action_hint == "retry_later"
    assert "github" not in gateway.verify_calls
    assert "discord" in gateway.verify_calls


def test_preflight_layer5_missing_expired_revoked_and_invalid_401_without_token_leak() -> None:
    secret_tok = "ghp_ULTRA_SECRET_DO_NOT_LEAK_999999"

    # 1. Missing
    svc_missing = WorkflowPreflightService(FakeConnectorGateway(), FakeCredentialProvider({}))
    rep_missing = asyncio.run(
        svc_missing.run_preflight(user_id=uuid4(), workflow=_valid_github_to_discord_workflow(), verify_live=True)
    )
    assert rep_missing.ok is False
    assert all(
        e.code == "CREDENTIAL_MISSING" and e.action_hint == "connect_service"
        for e in rep_missing.blocking_errors
    )

    # 2. Expired
    expired_creds = _valid_creds()
    expired_creds["github"] = UserCredentialRecord(
        service="github",
        credentials={"access_token": SecretStr(secret_tok)},
        expires_at=datetime.now(UTC) - timedelta(minutes=5),
    )
    svc_expired = WorkflowPreflightService(FakeConnectorGateway(), FakeCredentialProvider(expired_creds))
    rep_expired = asyncio.run(
        svc_expired.run_preflight(user_id=uuid4(), workflow=_valid_github_to_discord_workflow(), verify_live=True)
    )
    assert rep_expired.ok is False
    gh_err = next(e for e in rep_expired.blocking_errors if e.service == "github")
    assert gh_err.code == "CREDENTIAL_EXPIRED"
    assert gh_err.action_hint == "reconnect_service"

    # 3. Revoked
    revoked_creds = _valid_creds()
    revoked_creds["github"] = UserCredentialRecord(
        service="github",
        credentials={"access_token": SecretStr(secret_tok)},
        revoked_at=datetime.now(UTC) - timedelta(hours=1),
    )
    svc_revoked = WorkflowPreflightService(FakeConnectorGateway(), FakeCredentialProvider(revoked_creds))
    rep_revoked = asyncio.run(
        svc_revoked.run_preflight(user_id=uuid4(), workflow=_valid_github_to_discord_workflow(), verify_live=True)
    )
    assert rep_revoked.ok is False
    gh_rev = next(e for e in rep_revoked.blocking_errors if e.service == "github")
    assert gh_rev.code == "CREDENTIAL_REVOKED"
    assert gh_rev.action_hint == "reconnect_service"

    # 4. Invalid 401 token (connector echoes secret in detail -> MUST NOT leak in report!)
    gateway_401 = FakeConnectorGateway(
        verify_responses={
            "github": ConnectorClientError(401, f"Bad credentials for token {secret_tok}"),
            "discord": {"valid": True},
        }
    )
    svc_401 = WorkflowPreflightService(
        gateway_401, FakeCredentialProvider(_valid_creds(github_token=secret_tok))
    )
    rep_401 = asyncio.run(
        svc_401.run_preflight(user_id=uuid4(), workflow=_valid_github_to_discord_workflow(), verify_live=True)
    )
    assert rep_401.ok is False
    gh_401 = next(e for e in rep_401.blocking_errors if e.service == "github")
    assert gh_401.code == "CREDENTIAL_INVALID"
    assert gh_401.action_hint == "reconnect_service"
    assert secret_tok not in rep_401.model_dump_json()


def test_preflight_layer5_insufficient_github_scopes() -> None:
    gateway = FakeConnectorGateway(
        verify_responses={
            "github": {"valid": True, "scopes": ["read:user"]},
            "discord": {"valid": True},
        }
    )
    creds = FakeCredentialProvider(_valid_creds(github_scopes=["read:user"]))
    service = WorkflowPreflightService(gateway, creds)

    report = asyncio.run(
        service.run_preflight(user_id=uuid4(), workflow=_valid_github_to_discord_workflow(), verify_live=True)
    )

    assert report.ok is False
    scope_err = next(e for e in report.blocking_errors if e.code == "INSUFFICIENT_SCOPES")
    assert scope_err.service == "github"
    assert scope_err.action_hint == "reconnect_service"
    assert "repo" in scope_err.message


def test_preflight_schedule_cron_skips_token_check_while_checking_discord() -> None:
    wf = WorkflowCreateRequest(
        name="Daily Standup Reminder",
        trigger=TriggerSpec(
            service="schedule",
            action="cron",
            config={"cron": "0 9 * * 1-5", "timezone": "Europe/Paris"},
        ),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="discord",
                reaction="send_message",
                config={
                    "channel_id": "123456789012345678",
                    "content": "Standup at {{ trigger.triggered_at }}",
                },
            )
        ],
    )
    gateway = FakeConnectorGateway(
        health={"discord": True},
        verify_responses={"discord": {"valid": True}},
    )
    creds = FakeCredentialProvider(
        {
            "discord": UserCredentialRecord(
                service="discord",
                credentials={"bot_token": SecretStr("discord_valid_token_abc")},
            )
        }
    )
    service = WorkflowPreflightService(gateway, creds)

    report = asyncio.run(service.run_preflight(user_id=uuid4(), workflow=wf, verify_live=True))

    assert report.ok is True
    assert "schedule" not in creds.requested_services
    assert "schedule" not in gateway.health_calls
    assert "discord" in creds.requested_services
    assert "discord" in gateway.health_calls
    sched_health = next(c for c in report.checks if c.name == "health:schedule")
    assert sched_health.ok is True
    assert sched_health.detail == "Internal engine service"


def test_preflight_potential_loop_warning_is_non_blocking() -> None:
    wf = WorkflowCreateRequest(
        name="Self-looping GitHub issues",
        trigger=TriggerSpec(
            service="github",
            action="issue_created",
            config={"owner": "Crabe-Corp", "repo": "AREA"},
        ),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="github",
                reaction="create_issue",
                config={
                    "owner": "Crabe-Corp",
                    "repo": "AREA",
                    "title": "Follow-up: {{ trigger.title }}",
                },
            )
        ],
    )
    gateway = FakeConnectorGateway(
        health={"github": True},
        verify_responses={"github": {"valid": True, "scopes": ["repo"]}},
    )
    creds = FakeCredentialProvider(_valid_creds())
    service = WorkflowPreflightService(gateway, creds)

    report = asyncio.run(service.run_preflight(user_id=uuid4(), workflow=wf, verify_live=True))

    assert report.ok is True
    assert report.blocking_errors == []
    assert any(w.code == "POTENTIAL_LOOP_WARNING" and w.severity == "warning" for w in report.warnings)
