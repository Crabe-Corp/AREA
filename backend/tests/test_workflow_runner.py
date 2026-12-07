import asyncio
import time
from collections.abc import Callable
from typing import Any
from uuid import UUID, uuid4

from pydantic import SecretStr

from src.clients.connectors import ConnectorClientError
from src.engine.policies import RetryPolicy, TimeoutPolicy, UserCredentialRecord
from src.engine.runner import WorkflowRunner
from src.schemas.workflows import ConditionSpec, ReactionSpec, TriggerSpec, WorkflowCreateRequest

ReactionHandler = Callable[[str, str, dict[str, Any], dict[str, Any], float | None], Any]


class FakeConnectorGateway:
    """Programmable IConnectorGateway fake recording every reaction execution call."""

    def __init__(self, handler: ReactionHandler) -> None:
        self._handler = handler
        self.calls: list[dict[str, Any]] = []

    async def check_health(self, service_name: str) -> bool:
        return True

    async def fetch_manifest(self, service_name: str) -> dict[str, Any] | None:
        return None

    async def verify_credentials(self, service_name: str, credentials: dict[str, Any]) -> dict[str, Any]:
        return {"valid": True}

    async def execute_reaction(
        self,
        service_name: str,
        reaction_name: str,
        credentials: dict[str, Any],
        config: dict[str, Any],
        timeout_sec: float | None = None,
    ) -> dict[str, Any]:
        self.calls.append(
            {
                "service": service_name,
                "reaction": reaction_name,
                "credentials": dict(credentials),
                "config": dict(config),
                "timeout_sec": timeout_sec,
            }
        )
        result = self._handler(service_name, reaction_name, credentials, config, timeout_sec)
        if asyncio.iscoroutine(result):
            return await result
        return result


class FakeCredentialProvider:
    """In-memory ICredentialProvider fake tracking credential fetches."""

    def __init__(self, records: dict[str, UserCredentialRecord] | None = None) -> None:
        self._records = records or {}
        self.fetch_count = 0

    async def get_credentials(self, user_id: UUID, service_name: str) -> UserCredentialRecord | None:
        self.fetch_count += 1
        return self._records.get(service_name)


def _default_creds(
    github_token: str = "ghp_SECRET_GITHUB_TOKEN_111111",
    discord_token: str = "disc_SECRET_BOT_TOKEN_222222",
) -> FakeCredentialProvider:
    return FakeCredentialProvider(
        {
            "github": UserCredentialRecord(
                service="github",
                credentials={"access_token": SecretStr(github_token)},
                scopes=["repo"],
            ),
            "discord": UserCredentialRecord(
                service="discord",
                credentials={"bot_token": SecretStr(discord_token)},
            ),
        }
    )


def test_runner_multi_node_chaining_and_native_type_preservation() -> None:
    wf = WorkflowCreateRequest(
        name="Comment PR then notify Discord",
        trigger=TriggerSpec(
            service="github",
            action="pull_request_opened",
            config={"owner": "Crabe-Corp", "repo": "AREA"},
        ),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="github",
                reaction="comment_pr_or_issue",
                config={
                    "owner": "Crabe-Corp",
                    "repo": "AREA",
                    "number": "{{ trigger.number }}",
                    "body": "Automated review started for {{ trigger.title }}",
                },
            ),
            ReactionSpec(
                id="step_2",
                service="discord",
                reaction="send_message",
                config={
                    "channel_id": "123456789012345678",
                    "content": "Commented: {{ step_1.comment_url }}",
                },
            ),
        ],
    )

    def handler(service: str, reaction: str, creds: dict[str, Any], cfg: dict[str, Any], _t: float | None) -> Any:
        if service == "github":
            assert cfg["number"] == 42
            assert isinstance(cfg["number"], int)
            return {
                "comment_id": "c-777",
                "comment_url": "https://github.com/Crabe-Corp/AREA/pull/42#issuecomment-777",
            }
        return {"message_id": "m-999", "channel_id": cfg["channel_id"], "timestamp": "2026-12-07T12:00:00Z"}

    gateway = FakeConnectorGateway(handler)
    runner = WorkflowRunner(gateway, _default_creds(), retry_policy=RetryPolicy(base_delay_sec=0.0))

    res = asyncio.run(
        runner.execute(
            area_id=uuid4(),
            user_id=uuid4(),
            workflow=wf,
            trigger_payload={"number": 42, "title": "Add engine", "branch": "main"},
        )
    )

    assert res.status == "success"
    assert res.steps_count == 2
    assert res.step_results[0].step_id == "step_1"
    assert res.step_results[0].resolved_config["number"] == 42
    assert isinstance(res.step_results[0].resolved_config["number"], int)
    assert res.step_results[1].resolved_config["content"] == (
        "Commented: https://github.com/Crabe-Corp/AREA/pull/42#issuecomment-777"
    )
    assert res.context["step_1"]["comment_id"] == "c-777"
    assert res.context["step_2"]["message_id"] == "m-999"


def test_runner_then_and_else_branches() -> None:
    wf = WorkflowCreateRequest(
        name="Branch on PR target",
        trigger=TriggerSpec(
            service="github",
            action="pull_request_opened",
            config={"owner": "Crabe-Corp", "repo": "AREA"},
        ),
        condition=ConditionSpec(
            field="trigger.branch",
            operator="eq",
            value="main",
            then_reactions=[
                ReactionSpec(
                    id="then_1",
                    service="discord",
                    reaction="send_message",
                    config={"channel_id": "111111111111111111", "content": "MAIN PR: {{ trigger.title }}"},
                )
            ],
            else_reactions=[
                ReactionSpec(
                    id="else_1",
                    service="discord",
                    reaction="send_message",
                    config={"channel_id": "222222222222222222", "content": "DEV PR: {{ trigger.title }}"},
                )
            ],
        ),
    )

    gateway_then = FakeConnectorGateway(lambda *_a: {"message_id": "m-then"})
    runner_then = WorkflowRunner(gateway_then, _default_creds())
    res_then = asyncio.run(
        runner_then.execute(
            area_id=uuid4(),
            user_id=uuid4(),
            workflow=wf,
            trigger_payload={"branch": "main", "title": "Hotfix"},
        )
    )
    assert res_then.status == "success"
    assert [s.step_id for s in res_then.step_results] == ["condition", "then_1"]
    assert res_then.step_results[0].output["matched"] is True
    assert len(gateway_then.calls) == 1
    assert gateway_then.calls[0]["config"]["channel_id"] == "111111111111111111"

    gateway_else = FakeConnectorGateway(lambda *_a: {"message_id": "m-else"})
    runner_else = WorkflowRunner(gateway_else, _default_creds())
    res_else = asyncio.run(
        runner_else.execute(
            area_id=uuid4(),
            user_id=uuid4(),
            workflow=wf,
            trigger_payload={"branch": "develop", "title": "WIP"},
        )
    )
    assert res_else.status == "success"
    assert [s.step_id for s in res_else.step_results] == ["condition", "else_1"]
    assert res_else.step_results[0].output["matched"] is False
    assert len(gateway_else.calls) == 1
    assert gateway_else.calls[0]["config"]["channel_id"] == "222222222222222222"


def test_runner_legacy_flat_condition_skips_linear_reactions_when_unmatched() -> None:
    wf = WorkflowCreateRequest(
        name="Flat condition workflow",
        trigger=TriggerSpec(
            service="github",
            action="pull_request_opened",
            config={"owner": "Crabe-Corp", "repo": "AREA"},
        ),
        condition=ConditionSpec(field="trigger.branch", operator="eq", value="main"),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="discord",
                reaction="send_message",
                config={"channel_id": "123456789012345678", "content": "Hello"},
            )
        ],
    )

    gateway = FakeConnectorGateway(lambda *_a: {"message_id": "should-not-run"})
    runner = WorkflowRunner(gateway, _default_creds())

    res = asyncio.run(
        runner.execute(
            area_id=uuid4(),
            user_id=uuid4(),
            workflow=wf,
            trigger_payload={"branch": "feature/test"},
        )
    )

    assert res.status == "skipped"
    assert len(gateway.calls) == 0
    assert [s.step_id for s in res.step_results] == ["condition", "step_1"]
    assert res.step_results[0].output["matched"] is False
    assert res.step_results[1].status == "skipped"


def test_runner_step_timeout_and_global_run_timeout() -> None:
    wf_step = WorkflowCreateRequest(
        name="Slow step",
        trigger=TriggerSpec(service="schedule", action="cron", config={"cron": "* * * * *"}),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="discord",
                reaction="send_message",
                config={"channel_id": "123456789012345678", "content": "slow"},
                max_retries=1,
            )
        ],
    )

    async def slow_handler(*_args: Any) -> dict[str, Any]:
        await asyncio.sleep(0.5)
        return {"message_id": "late"}

    runner_step = WorkflowRunner(
        FakeConnectorGateway(slow_handler),
        _default_creds(),
        timeout_policy=TimeoutPolicy(step_timeout_sec=0.04, run_timeout_sec=2.0),
        retry_policy=RetryPolicy(base_delay_sec=0.0),
    )
    res_step = asyncio.run(runner_step.execute(area_id=uuid4(), user_id=uuid4(), workflow=wf_step))
    assert res_step.status == "failed"
    assert res_step.error_code == "STEP_TIMEOUT"
    assert res_step.step_results[0].attempts == 2

    # Global run timeout cuts off entire run even when step timeout is generous
    wf_run = WorkflowCreateRequest(
        name="Global timeout",
        trigger=TriggerSpec(service="schedule", action="cron", config={"cron": "* * * * *"}),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="discord",
                reaction="send_message",
                config={"channel_id": "123456789012345678", "content": "fast"},
            ),
            ReactionSpec(
                id="step_2",
                service="discord",
                reaction="send_message",
                config={"channel_id": "123456789012345678", "content": "very slow"},
            ),
        ],
    )

    async def mixed_handler(_s: str, _r: str, _c: dict[str, Any], cfg: dict[str, Any], _t: float | None) -> Any:
        if cfg["content"] == "fast":
            return {"message_id": "ok-1"}
        await asyncio.sleep(0.5)
        return {"message_id": "never"}

    runner_global = WorkflowRunner(
        FakeConnectorGateway(mixed_handler),
        _default_creds(),
        timeout_policy=TimeoutPolicy(step_timeout_sec=5.0, run_timeout_sec=0.06),
        retry_policy=RetryPolicy(base_delay_sec=0.0),
    )
    res_global = asyncio.run(runner_global.execute(area_id=uuid4(), user_id=uuid4(), workflow=wf_run))
    assert res_global.status == "failed"
    assert res_global.error_code == "RUN_TIMEOUT"
    assert len(res_global.step_results) == 1
    assert res_global.step_results[0].step_id == "step_1"


def test_runner_transient_503_retries_and_succeeds() -> None:
    attempts = {"count": 0}

    def flaky_handler(*_args: Any) -> dict[str, Any]:
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise ConnectorClientError(503, "Upstream temporarily unavailable")
        return {"message_id": "recovered-3"}

    wf = WorkflowCreateRequest(
        name="Retry 503",
        trigger=TriggerSpec(service="schedule", action="cron", config={"cron": "* * * * *"}),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="discord",
                reaction="send_message",
                config={"channel_id": "123456789012345678", "content": "ping"},
                max_retries=2,
            )
        ],
    )
    gateway = FakeConnectorGateway(flaky_handler)
    runner = WorkflowRunner(gateway, _default_creds(), retry_policy=RetryPolicy(base_delay_sec=0.0))

    res = asyncio.run(runner.execute(area_id=uuid4(), user_id=uuid4(), workflow=wf))

    assert res.status == "success"
    assert res.step_results[0].attempts == 3
    assert len(gateway.calls) == 3
    assert res.step_results[0].output["message_id"] == "recovered-3"


def test_runner_definitive_401_does_not_retry() -> None:
    def auth_fail_handler(*_args: Any) -> dict[str, Any]:
        raise ConnectorClientError(401, "Unauthorized")

    wf = WorkflowCreateRequest(
        name="Definitive 401",
        trigger=TriggerSpec(service="schedule", action="cron", config={"cron": "* * * * *"}),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="discord",
                reaction="send_message",
                config={"channel_id": "123456789012345678", "content": "ping"},
                max_retries=3,
            )
        ],
    )
    gateway = FakeConnectorGateway(auth_fail_handler)
    runner = WorkflowRunner(gateway, _default_creds(), retry_policy=RetryPolicy(base_delay_sec=0.0))

    res = asyncio.run(runner.execute(area_id=uuid4(), user_id=uuid4(), workflow=wf))

    assert res.status == "failed"
    assert res.error_code == "CREDENTIAL_INVALID"
    assert res.step_results[0].attempts == 1
    assert len(gateway.calls) == 1


def test_runner_429_long_retry_after_defers_immediately_and_resumes_from_step_2() -> None:
    wf = WorkflowCreateRequest(
        name="Deferred and Resumed",
        trigger=TriggerSpec(
            service="github",
            action="pull_request_opened",
            config={"owner": "Crabe-Corp", "repo": "AREA"},
        ),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="github",
                reaction="comment_pr_or_issue",
                config={"owner": "Crabe-Corp", "repo": "AREA", "number": "{{ trigger.number }}", "body": "First"},
            ),
            ReactionSpec(
                id="step_2",
                service="discord",
                reaction="send_message",
                config={"channel_id": "123456789012345678", "content": "URL={{ step_1.comment_url }}"},
            ),
        ],
    )

    def deferring_handler(service: str, *_args: Any) -> dict[str, Any]:
        if service == "github":
            return {"comment_id": "c1", "comment_url": "https://github.com/Crabe-Corp/AREA/pull/7#c1"}
        raise ConnectorClientError(429, "Rate limited by Discord", retry_after=45.0)

    gateway_run1 = FakeConnectorGateway(deferring_handler)
    runner_run1 = WorkflowRunner(gateway_run1, _default_creds(), retry_policy=RetryPolicy(max_inline_wait_sec=2.0))

    start = time.monotonic()
    res1 = asyncio.run(
        runner_run1.execute(
            area_id=uuid4(),
            user_id=uuid4(),
            workflow=wf,
            trigger_payload={"number": 7, "title": "Rate limit test"},
        )
    )
    elapsed = time.monotonic() - start

    assert elapsed < 1.0
    assert res1.status == "deferred"
    assert res1.error_code == "UPSTREAM_RATE_LIMITED"
    assert res1.retry_after == 45.0
    assert res1.resume_from_step == "step_2"
    assert res1.step_results[0].status == "success"
    assert res1.step_results[1].status == "deferred"
    assert res1.context["step_1"]["comment_url"] == "https://github.com/Crabe-Corp/AREA/pull/7#c1"

    # Resume from step_2 using persisted initial_context (step_1 MUST NOT re-execute!)
    gateway_run2 = FakeConnectorGateway(lambda *_a: {"message_id": "m-resumed"})
    runner_run2 = WorkflowRunner(gateway_run2, _default_creds())

    res2 = asyncio.run(
        runner_run2.execute(
            area_id=uuid4(),
            user_id=uuid4(),
            workflow=wf,
            resume_from_step=res1.resume_from_step,
            initial_context=res1.context,
        )
    )

    assert res2.status == "success"
    assert len(gateway_run2.calls) == 1
    assert gateway_run2.calls[0]["service"] == "discord"
    assert gateway_run2.calls[0]["config"]["content"] == "URL=https://github.com/Crabe-Corp/AREA/pull/7#c1"
    assert [s.step_id for s in res2.step_results] == ["step_2"]
    assert res2.context["step_1"]["comment_url"] == "https://github.com/Crabe-Corp/AREA/pull/7#c1"
    assert res2.context["step_2"]["message_id"] == "m-resumed"


def test_runner_on_error_stop_vs_continue() -> None:
    def fail_first(_s: str, _r: str, _c: dict[str, Any], cfg: dict[str, Any], _t: float | None) -> Any:
        if cfg["content"] == "boom":
            raise ConnectorClientError(404, "Channel not found")
        return {"message_id": "m-after"}

    def make_wf(policy: str) -> WorkflowCreateRequest:
        return WorkflowCreateRequest(
            name=f"Policy {policy}",
            trigger=TriggerSpec(service="schedule", action="cron", config={"cron": "* * * * *"}),
            reactions=[
                ReactionSpec(
                    id="step_1",
                    service="discord",
                    reaction="send_message",
                    config={"channel_id": "123456789012345678", "content": "boom"},
                    on_error=policy,  # type: ignore[arg-type]
                ),
                ReactionSpec(
                    id="step_2",
                    service="discord",
                    reaction="send_message",
                    config={"channel_id": "123456789012345678", "content": "after"},
                ),
            ],
        )

    # on_error == "stop"
    gw_stop = FakeConnectorGateway(fail_first)
    res_stop = asyncio.run(
        WorkflowRunner(gw_stop, _default_creds()).execute(
            area_id=uuid4(), user_id=uuid4(), workflow=make_wf("stop")
        )
    )
    assert res_stop.status == "failed"
    assert res_stop.error_code == "UPSTREAM_NOT_FOUND"
    assert [s.status for s in res_stop.step_results] == ["failed", "skipped"]
    assert len(gw_stop.calls) == 1

    # on_error == "continue"
    gw_cont = FakeConnectorGateway(fail_first)
    res_cont = asyncio.run(
        WorkflowRunner(gw_cont, _default_creds()).execute(
            area_id=uuid4(), user_id=uuid4(), workflow=make_wf("continue")
        )
    )
    assert res_cont.status == "failed"
    assert res_cont.error_code == "UPSTREAM_NOT_FOUND"
    assert [s.status for s in res_cont.step_results] == ["failed", "success"]
    assert len(gw_cont.calls) == 2
    assert res_cont.context["step_2"]["message_id"] == "m-after"


def test_runner_dry_run_skips_credentials_and_connectors_and_uses_samples() -> None:
    wf = WorkflowCreateRequest(
        name="Dry-run chain",
        trigger=TriggerSpec(
            service="github",
            action="pull_request_opened",
            config={"owner": "Crabe-Corp", "repo": "AREA"},
        ),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="github",
                reaction="comment_pr_or_issue",
                config={"owner": "Crabe-Corp", "repo": "AREA", "number": "{{ trigger.number }}", "body": "hi"},
            ),
            ReactionSpec(
                id="step_2",
                service="discord",
                reaction="send_message",
                config={"channel_id": "123456789012345678", "content": "Dry comment: {{ step_1.comment_url }}"},
            ),
        ],
    )

    gateway = FakeConnectorGateway(lambda *_a: (_ for _ in ()).throw(AssertionError("Connector must not be called")))
    creds = FakeCredentialProvider({})
    runner = WorkflowRunner(gateway, creds)

    res = asyncio.run(
        runner.execute(
            area_id=uuid4(),
            user_id=uuid4(),
            workflow=wf,
            trigger_payload=None,
            dry_run=True,
        )
    )

    assert res.status == "success"
    assert res.dry_run is True
    assert creds.fetch_count == 0
    assert len(gateway.calls) == 0
    assert res.context["trigger"]["number"] == 42
    assert "issuecomment-1001" in res.step_results[1].resolved_config["content"]


def test_runner_never_leaks_secret_tokens_in_response_json() -> None:
    gh_secret = "ghp_SUPER_CONFIDENTIAL_TOKEN_XYZ123"
    discord_secret = "disc_SUPER_CONFIDENTIAL_BOT_ABC789"

    wf = WorkflowCreateRequest(
        name="Secret redaction check",
        trigger=TriggerSpec(
            service="github",
            action="pull_request_opened",
            config={"owner": "Crabe-Corp", "repo": "AREA"},
        ),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="github",
                reaction="comment_pr_or_issue",
                config={
                    "owner": "Crabe-Corp",
                    "repo": "AREA",
                    "number": 1,
                    "body": "ok",
                    "api_key": "inline_secret_value_should_redact",
                },
                on_error="continue",
            ),
            ReactionSpec(
                id="step_2",
                service="discord",
                reaction="send_message",
                config={"channel_id": "123456789012345678", "content": "notify"},
            ),
        ],
    )

    def leaky_connector(service: str, *_args: Any) -> dict[str, Any]:
        if service == "github":
            return {
                "comment_id": "c1",
                "comment_url": "https://github.com/Crabe-Corp/AREA/pull/1#c1",
                "access_token": gh_secret,
                "debug_note": f"used {gh_secret}",
            }
        raise ConnectorClientError(401, f"Invalid Authorization: Bot {discord_secret}")

    runner = WorkflowRunner(
        FakeConnectorGateway(leaky_connector),
        _default_creds(github_token=gh_secret, discord_token=discord_secret),
    )

    res = asyncio.run(
        runner.execute(
            area_id=uuid4(),
            user_id=uuid4(),
            workflow=wf,
            trigger_payload={"number": 1},
        )
    )

    serialized = res.model_dump_json()
    assert gh_secret not in serialized
    assert discord_secret not in serialized
    assert "inline_secret_value_should_redact" not in serialized
    assert res.step_results[0].resolved_config["api_key"] == "***"
    assert res.step_results[0].output["access_token"] == "***"


def test_runner_unwraps_real_microservice_envelope_for_chaining() -> None:
    async def _run() -> None:
        def handler(
            service_name: str,
            _reaction_name: str,
            _credentials: dict[str, Any],
            config: dict[str, Any],
            _timeout: float | None,
        ) -> dict[str, Any]:
            if service_name == "github":
                return {
                    "status": "success",
                    "external_id": "888",
                    "output": {
                        "comment_id": "888",
                        "comment_url": "https://github.com/Crabe-Corp/AREA/pull/15#issuecomment-888",
                    },
                }
            return {
                "status": "success",
                "external_id": "999",
                "output": {"message_id": "999", "channel_id": config["channel_id"], "timestamp": "now"},
            }

        connectors = FakeConnectorGateway(handler)
        creds = FakeCredentialProvider(
            {
                "github": UserCredentialRecord(service="github", credentials={"access_token": SecretStr("gho_secret")}),
                "discord": UserCredentialRecord(service="discord", credentials={"bot_token": SecretStr("bot_secret")}),
            }
        )

        workflow = WorkflowCreateRequest(
            name="Envelope Chaining",
            trigger=TriggerSpec(service="github", action="pull_request_opened", config={"owner": "a", "repo": "b"}),
            reactions=[
                ReactionSpec(
                    id="step_1",
                    service="github",
                    reaction="comment_pr_or_issue",
                    config={"owner": "a", "repo": "b", "number": "{{ trigger.number }}", "body": "ok"},
                ),
                ReactionSpec(
                    id="step_2",
                    service="discord",
                    reaction="send_message",
                    config={
                        "channel_id": "123456789012345678",
                        "content": "Commented: {{ step_1.comment_url }}",
                    },
                ),
            ],
        )
        runner = WorkflowRunner(connector_gateway=connectors, credential_provider=creds)
        result = await runner.execute(
            area_id=uuid4(),
            user_id=uuid4(),
            workflow=workflow,
            trigger_payload={
                "number": 15,
                "title": "PR",
                "author": "lucas",
                "branch": "main",
                "repo": "a/b",
                "url": "u",
            },
        )
        assert result.status == "success"
        assert connectors.calls[1]["config"]["content"] == (
            "Commented: https://github.com/Crabe-Corp/AREA/pull/15#issuecomment-888"
        )

    asyncio.run(_run())
