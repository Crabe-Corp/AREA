import pytest

from src.engine.condition import ConditionEvaluationError, ConditionOutcome, evaluate_condition
from src.engine.interpolator import PURE_PLACEHOLDER_RE, interpolate_config, interpolate_str, resolve_path
from src.engine.policies import MAX_WORKFLOW_NODES
from src.engine.validator import (
    WorkflowValidationError,
    normalize_workflow_node_ids,
    validate_workflow,
    validate_workflow_detailed,
)
from src.schemas.workflows import ConditionSpec, ReactionSpec, TriggerSpec, WorkflowCreateRequest


def test_condition_eq_and_neq_types() -> None:
    ctx = {
        "trigger": {
            "branch": "main",
            "number": 42,
            "is_draft": False,
            "flag": True,
            "empty": None,
        },
        "step_1": {"state": "open"},
    }

    # Exact case-sensitive string equality
    res = evaluate_condition(ConditionSpec(field="trigger.branch", operator="eq", value="main"), ctx)
    assert res == ConditionOutcome(
        matched=True, field="trigger.branch", operator="eq", actual_value="main", expected_value="main"
    )
    assert evaluate_condition(ConditionSpec(field="trigger.branch", operator="eq", value="Main"), ctx).matched is False
    assert evaluate_condition(ConditionSpec(field="trigger.branch", operator="neq", value="dev"), ctx).matched is True
    assert evaluate_condition(ConditionSpec(field="trigger.branch", operator="neq", value="main"), ctx).matched is False

    # Node output field
    assert evaluate_condition(ConditionSpec(field="step_1.state", operator="eq", value="open"), ctx).matched is True

    # Strict bool vs int handling (avoid Python True == 1 / False == 0 pitfall)
    assert evaluate_condition(ConditionSpec(field="trigger.flag", operator="eq", value=True), ctx).matched is True
    assert evaluate_condition(ConditionSpec(field="trigger.flag", operator="eq", value=1), ctx).matched is False
    assert evaluate_condition(ConditionSpec(field="trigger.is_draft", operator="eq", value=0), ctx).matched is False
    assert evaluate_condition(ConditionSpec(field="trigger.is_draft", operator="neq", value=0), ctx).matched is True
    assert evaluate_condition(ConditionSpec(field="trigger.number", operator="eq", value=42), ctx).matched is True
    assert evaluate_condition(ConditionSpec(field="trigger.number", operator="eq", value="42"), ctx).matched is False

    # None equality
    assert evaluate_condition(ConditionSpec(field="trigger.empty", operator="eq", value=None), ctx).matched is True
    assert evaluate_condition(ConditionSpec(field="trigger.empty", operator="neq", value=""), ctx).matched is True


def test_condition_contains_and_not_contains() -> None:
    ctx = {
        "trigger": {
            "title": "feat: add workflow conditions",
            "labels": ["bug", "priority-high", 1],
            "tag_set": {"alpha", "beta"},
            "nullable": None,
            "count": 10,
        }
    }

    # String substring
    assert evaluate_condition(ConditionSpec(field="trigger.title", operator="contains", value="workflow"), ctx).matched
    assert not evaluate_condition(
        ConditionSpec(field="trigger.title", operator="contains", value="Workflow"), ctx
    ).matched
    assert evaluate_condition(
        ConditionSpec(field="trigger.title", operator="not_contains", value="hotfix"), ctx
    ).matched
    assert not evaluate_condition(
        ConditionSpec(field="trigger.title", operator="not_contains", value="feat:"), ctx
    ).matched

    # List & set membership (also avoids bool == int trap)
    assert evaluate_condition(ConditionSpec(field="trigger.labels", operator="contains", value="bug"), ctx).matched
    assert not evaluate_condition(ConditionSpec(field="trigger.labels", operator="contains", value=True), ctx).matched
    assert evaluate_condition(
        ConditionSpec(field="trigger.labels", operator="not_contains", value="wontfix"), ctx
    ).matched
    assert evaluate_condition(ConditionSpec(field="trigger.tag_set", operator="contains", value="alpha"), ctx).matched

    # None actual -> contains False, not_contains True
    assert not evaluate_condition(ConditionSpec(field="trigger.nullable", operator="contains", value="a"), ctx).matched
    assert evaluate_condition(ConditionSpec(field="trigger.nullable", operator="not_contains", value="a"), ctx).matched

    # Non-iterable scalar raises ConditionEvaluationError
    with pytest.raises(ConditionEvaluationError):
        evaluate_condition(ConditionSpec(field="trigger.count", operator="contains", value="1"), ctx)


def test_condition_gt_and_lt() -> None:
    ctx = {
        "trigger": {
            "duration": 45,
            "score": "9.5",
            "flag": True,
            "title": "not-a-number",
            "nullable": None,
            "nan_str": "nan",
        }
    }

    assert evaluate_condition(ConditionSpec(field="trigger.duration", operator="gt", value=30), ctx).matched is True
    assert evaluate_condition(ConditionSpec(field="trigger.duration", operator="gt", value=45), ctx).matched is False
    assert evaluate_condition(ConditionSpec(field="trigger.duration", operator="lt", value=60), ctx).matched is True
    assert evaluate_condition(ConditionSpec(field="trigger.score", operator="gt", value=9.0), ctx).matched is True
    assert evaluate_condition(ConditionSpec(field="trigger.score", operator="lt", value="10"), ctx).matched is True

    # Non-numeric, bool, None, NaN all raise ConditionEvaluationError
    for field, expected in [
        ("trigger.title", 10),
        ("trigger.flag", 0),
        ("trigger.duration", True),
        ("trigger.nullable", 1),
        ("trigger.duration", "abc"),
        ("trigger.nan_str", 1),
    ]:
        with pytest.raises(ConditionEvaluationError):
            evaluate_condition(ConditionSpec(field=field, operator="gt", value=expected), ctx)
        with pytest.raises(ConditionEvaluationError):
            evaluate_condition(ConditionSpec(field=field, operator="lt", value=expected), ctx)


def test_condition_exists_and_is_empty() -> None:
    ctx = {
        "trigger": {
            "present_str": "hello",
            "empty_str": "",
            "zero": 0,
            "false_val": False,
            "none_val": None,
            "empty_list": [],
            "non_empty_list": [1],
            "empty_dict": {},
            "non_empty_dict": {"k": "v"},
        }
    }

    # exists: missing key returns matched=False without raising
    missing_exists = evaluate_condition(ConditionSpec(field="trigger.missing_key", operator="exists"), ctx)
    assert missing_exists.matched is False
    assert missing_exists.actual_value is None

    assert evaluate_condition(ConditionSpec(field="trigger.none_val", operator="exists"), ctx).matched is False
    assert evaluate_condition(ConditionSpec(field="trigger.present_str", operator="exists"), ctx).matched is True
    assert evaluate_condition(ConditionSpec(field="trigger.empty_str", operator="exists"), ctx).matched is True
    assert evaluate_condition(ConditionSpec(field="trigger.zero", operator="exists"), ctx).matched is True
    assert evaluate_condition(ConditionSpec(field="trigger.false_val", operator="exists"), ctx).matched is True

    # is_empty: missing / None / "" / [] / {} -> True; 0 / False / non-empty -> False
    assert evaluate_condition(ConditionSpec(field="trigger.missing_key", operator="is_empty"), ctx).matched is True
    assert evaluate_condition(ConditionSpec(field="trigger.none_val", operator="is_empty"), ctx).matched is True
    assert evaluate_condition(ConditionSpec(field="trigger.empty_str", operator="is_empty"), ctx).matched is True
    assert evaluate_condition(ConditionSpec(field="trigger.empty_list", operator="is_empty"), ctx).matched is True
    assert evaluate_condition(ConditionSpec(field="trigger.empty_dict", operator="is_empty"), ctx).matched is True

    assert evaluate_condition(ConditionSpec(field="trigger.present_str", operator="is_empty"), ctx).matched is False
    assert evaluate_condition(ConditionSpec(field="trigger.zero", operator="is_empty"), ctx).matched is False
    assert evaluate_condition(ConditionSpec(field="trigger.false_val", operator="is_empty"), ctx).matched is False
    assert evaluate_condition(ConditionSpec(field="trigger.non_empty_list", operator="is_empty"), ctx).matched is False
    assert evaluate_condition(ConditionSpec(field="trigger.non_empty_dict", operator="is_empty"), ctx).matched is False


def test_condition_missing_key_forbidden_segment_and_unsupported_operator() -> None:
    ctx = {"trigger": {"branch": "main"}}

    with pytest.raises(ConditionEvaluationError, match="Missing placeholder"):
        evaluate_condition(ConditionSpec(field="trigger.missing", operator="eq", value="main"), ctx)

    with pytest.raises(ConditionEvaluationError, match="Invalid placeholder segment"):
        evaluate_condition(ConditionSpec(field="trigger.__class__", operator="exists"), ctx)

    bad_cond = ConditionSpec.model_construct(field="trigger.branch", operator="regex", value=".*")
    with pytest.raises(ConditionEvaluationError, match="Unsupported condition operator"):
        evaluate_condition(bad_cond, ctx)


# ---------------------------------------------------------------------------
# Interpolator native type preservation & multi-node tests
# ---------------------------------------------------------------------------


def test_interpolator_preserves_native_types_and_multi_node_paths() -> None:
    context = {
        "trigger": {
            "number": 42,
            "is_open": True,
            "labels": ["backend", "mvp"],
            "meta": {"priority": 1, "active": False},
            "author": "octocat",
        },
        "step_1": {
            "issue_number": 99,
            "issue_url": "https://github.com/Crabe-Corp/AREA/issues/99",
        },
    }

    assert PURE_PLACEHOLDER_RE.match("{{ trigger.number }}") is not None
    assert PURE_PLACEHOLDER_RE.match("PR #{{ trigger.number }}") is None
    assert resolve_path("step_1.issue_url", context) == "https://github.com/Crabe-Corp/AREA/issues/99"

    resolved = interpolate_config(
        {
            "number": "{{ trigger.number }}",
            "is_open": "{{ trigger.is_open }}",
            "labels": "{{ trigger.labels }}",
            "meta": "{{ trigger.meta }}",
            "issue_ref": "{{ step_1.issue_number }}",
            "body": "Created {{ step_1.issue_url }} for {{ trigger.author }}",
            "nested": [{"id": "{{ step_1.issue_number }}"}, "static"],
        },
        context,
    )

    assert resolved["number"] == 42 and type(resolved["number"]) is int
    assert resolved["is_open"] is True and type(resolved["is_open"]) is bool
    assert resolved["labels"] == ["backend", "mvp"] and isinstance(resolved["labels"], list)
    assert resolved["meta"] == {"priority": 1, "active": False} and isinstance(resolved["meta"], dict)
    assert resolved["issue_ref"] == 99 and type(resolved["issue_ref"]) is int
    assert resolved["body"] == "Created https://github.com/Crabe-Corp/AREA/issues/99 for octocat"
    assert resolved["nested"] == [{"id": 99}, "static"]

    assert interpolate_str("Issue {{ step_1.issue_url }}", context) == (
        "Issue https://github.com/Crabe-Corp/AREA/issues/99"
    )

    with pytest.raises(ValueError, match="Invalid placeholder segment"):
        resolve_path("step_1.__dict__", context)


# ---------------------------------------------------------------------------
# Validator tests (normalization, multi-node, branches, formats, loops)
# ---------------------------------------------------------------------------


def test_normalize_workflow_node_ids_is_deterministic_and_non_mutating() -> None:
    wf = WorkflowCreateRequest(
        name="Normalize Test",
        trigger=TriggerSpec(service="github", action="pull_request_opened", config={"owner": "org", "repo": "area"}),
        reactions=[
            ReactionSpec(
                service="github",
                reaction="create_issue",
                config={"owner": "org", "repo": "area", "title": "A"},
            ),
            ReactionSpec(id="step_2", service="discord", reaction="send_message", config={"content": "B"}),
        ],
        condition=ConditionSpec(
            field="trigger.branch",
            operator="eq",
            value="main",
            then_reactions=[ReactionSpec(service="discord", reaction="send_message", config={"content": "then"})],
            else_reactions=[ReactionSpec(service="discord", reaction="send_message", config={"content": "else"})],
        ),
    )

    normalized = normalize_workflow_node_ids(wf)

    # Original model untouched
    assert wf.reactions[0].id is None
    assert wf.condition is not None and wf.condition.then_reactions[0].id is None

    # Assigned IDs skip already-used step_2
    assert [r.id for r in normalized.reactions] == ["step_1", "step_2"]
    assert normalized.condition is not None
    assert [r.id for r in normalized.condition.then_reactions] == ["step_3"]
    assert [r.id for r in normalized.condition.else_reactions] == ["step_4"]


def test_validator_multi_node_chaining_and_forward_ref_rejection() -> None:
    valid_wf = WorkflowCreateRequest(
        name="PR -> Create Issue -> Notify Discord",
        trigger=TriggerSpec(
            service="github",
            action="pull_request_opened",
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
                    "title": "Track PR {{ trigger.title }}",
                },
            ),
            ReactionSpec(
                id="step_2",
                service="discord",
                reaction="send_message",
                config={
                    "channel_id": "123456789012345678",
                    "content": "Issue created: {{ step_1.issue_url }}",
                },
            ),
        ],
    )
    errors, warnings = validate_workflow_detailed(valid_wf)
    assert errors == []
    assert warnings == []

    # Forward reference (step_1 references step_2 before step_2 runs) must be rejected
    forward_ref_wf = WorkflowCreateRequest(
        name="Invalid forward ref",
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
                config={"channel_id": "123456789012345678", "content": "{{ step_2.issue_url }}"},
            ),
            ReactionSpec(
                id="step_2",
                service="github",
                reaction="create_issue",
                config={"owner": "Crabe-Corp", "repo": "AREA", "title": "Later"},
            ),
        ],
    )
    errors, _ = validate_workflow_detailed(forward_ref_wf)
    assert any(issue.code == "UNKNOWN_PLACEHOLDER_KEY" and issue.node_id == "step_1" for issue in errors)


def test_validator_rejects_cross_branch_then_else_references() -> None:
    wf = WorkflowCreateRequest(
        name="Cross-branch leak",
        trigger=TriggerSpec(
            service="github",
            action="pull_request_opened",
            config={"owner": "Crabe-Corp", "repo": "AREA"},
        ),
        reactions=[
            ReactionSpec(
                id="linear_1",
                service="github",
                reaction="create_issue",
                config={"owner": "Crabe-Corp", "repo": "AREA", "title": "Init"},
            )
        ],
        condition=ConditionSpec(
            field="linear_1.state",
            operator="eq",
            value="open",
            then_reactions=[
                ReactionSpec(
                    id="then_step",
                    service="github",
                    reaction="create_issue",
                    config={"owner": "Crabe-Corp", "repo": "AREA", "title": "From {{ linear_1.issue_url }}"},
                ),
                ReactionSpec(
                    id="then_leak",
                    service="discord",
                    reaction="send_message",
                    config={"channel_id": "123456789012345678", "content": "Illegal {{ else_step.message_id }}"},
                ),
            ],
            else_reactions=[
                ReactionSpec(
                    id="else_step",
                    service="discord",
                    reaction="send_message",
                    config={"channel_id": "123456789012345678", "content": "Illegal {{ then_step.issue_url }}"},
                )
            ],
        ),
    )

    errors, _ = validate_workflow_detailed(wf)
    error_nodes = {(issue.code, issue.node_id) for issue in errors}
    assert ("UNKNOWN_PLACEHOLDER_KEY", "then_leak") in error_nodes
    assert ("UNKNOWN_PLACEHOLDER_KEY", "else_step") in error_nodes
    # linear_1.state in condition.field and linear_1.issue_url in then_step are valid
    assert all(issue.node_id != "condition" for issue in errors)
    assert all(issue.node_id != "then_step" for issue in errors)


def test_validator_rejects_duplicate_ids_reserved_trigger_and_node_limit() -> None:
    dup_wf = WorkflowCreateRequest(
        name="Duplicate IDs",
        trigger=TriggerSpec(service="schedule", action="interval", config={"interval_sec": 60}),
        reactions=[
            ReactionSpec(id="dup_node", service="discord", reaction="send_message", config={"content": "a"}),
        ],
        condition=ConditionSpec(
            field="trigger.run_id",
            operator="exists",
            then_reactions=[
                ReactionSpec(id="dup_node", service="discord", reaction="send_message", config={"content": "b"}),
            ],
            else_reactions=[
                ReactionSpec(id="trigger", service="discord", reaction="send_message", config={"content": "c"}),
                ReactionSpec(id="1bad-id", service="discord", reaction="send_message", config={"content": "d"}),
            ],
        ),
    )
    errors, _ = validate_workflow_detailed(dup_wf)
    structure_errors = [issue for issue in errors if issue.code == "INVALID_STRUCTURE"]
    assert len(structure_errors) == 3

    too_many_wf = WorkflowCreateRequest(
        name="Too many nodes",
        trigger=TriggerSpec(service="schedule", action="interval", config={"interval_sec": 60}),
        reactions=[
            ReactionSpec(service="discord", reaction="send_message", config={"content": f"msg {i}"})
            for i in range(MAX_WORKFLOW_NODES + 1)
        ],
    )
    errors, _ = validate_workflow_detailed(too_many_wf)
    assert any(issue.code == "INVALID_STRUCTURE" and "maximum" in issue.message.lower() for issue in errors)


def test_validator_static_param_formats_cron_interval_snowflake_and_github_slug() -> None:
    # Valid 5-field cron
    valid_cron = WorkflowCreateRequest(
        name="Weekday morning digest",
        trigger=TriggerSpec(service="schedule", action="cron", config={"cron": "0 8 * * 1-5"}),
        reactions=[
            ReactionSpec(
                service="discord",
                reaction="send_message",
                config={"channel_id": "123456789012345678", "content": "Digest at {{ trigger.triggered_at }}"},
            )
        ],
    )
    errors, _ = validate_workflow_detailed(valid_cron)
    assert errors == []

    # Invalid cron expressions
    for bad_cron in ["0 8 * *", "0 8 * * * *", "60 8 * * *", "* 25 * * *", "*/0 * * * *", "5-2 * * * *", "bad"]:
        wf = WorkflowCreateRequest(
            name="Bad cron",
            trigger=TriggerSpec(service="schedule", action="cron", config={"cron": bad_cron}),
            reactions=[ReactionSpec(service="discord", reaction="send_message", config={"content": "hi"})],
        )
        errors, _ = validate_workflow_detailed(wf)
        assert any(issue.code == "INVALID_PARAM_FORMAT" and issue.field == "trigger.config.cron" for issue in errors)

    # Invalid interval_sec (< 10 or bool)
    for bad_interval in [5, 0, True, "30"]:
        wf = WorkflowCreateRequest(
            name="Bad interval",
            trigger=TriggerSpec(service="schedule", action="interval", config={"interval_sec": bad_interval}),
            reactions=[ReactionSpec(service="discord", reaction="send_message", config={"content": "hi"})],
        )
        errors, _ = validate_workflow_detailed(wf)
        assert any(
            issue.code == "INVALID_PARAM_FORMAT" and issue.field == "trigger.config.interval_sec" for issue in errors
        )

    # Invalid Discord snowflake and GitHub slugs, plus missing required param
    bad_params_wf = WorkflowCreateRequest(
        name="Bad static params",
        trigger=TriggerSpec(service="github", action="pull_request_opened", config={"owner": "..", "repo": "bad/repo"}),
        reactions=[
            ReactionSpec(
                id="r1",
                service="discord",
                reaction="send_message",
                config={"channel_id": "12345", "content": "short id"},
            ),
            ReactionSpec(
                id="r2",
                service="github",
                reaction="create_issue",
                config={"owner": "ok-org", "repo": "ok-repo"},  # missing title
            ),
        ],
    )
    errors, _ = validate_workflow_detailed(bad_params_wf)
    codes_by_field = {(issue.field, issue.code) for issue in errors}
    assert ("trigger.config.owner", "INVALID_PARAM_FORMAT") in codes_by_field
    assert ("trigger.config.repo", "INVALID_PARAM_FORMAT") in codes_by_field
    assert ("reactions[0].config.channel_id", "INVALID_PARAM_FORMAT") in codes_by_field
    assert ("reactions[1].config.title", "MISSING_REQUIRED_PARAM") in codes_by_field

    # Dynamic placeholder values bypass static format checks
    dynamic_wf = WorkflowCreateRequest(
        name="Dynamic snowflake",
        trigger=TriggerSpec(
            service="discord",
            action="new_message",
            config={"channel_id": "123456789012345678"},
        ),
        reactions=[
            ReactionSpec(
                service="discord",
                reaction="send_message",
                config={"channel_id": "{{ trigger.channel_id }}", "content": "Echo: {{ trigger.content }}"},
            )
        ],
    )
    errors, warnings = validate_workflow_detailed(dynamic_wf)
    assert errors == []
    assert warnings == []


def test_validator_potential_loop_warnings() -> None:
    # Discord same channel with ignore_bots=False -> non-blocking warning
    discord_loop = WorkflowCreateRequest(
        name="Discord loop",
        trigger=TriggerSpec(
            service="discord",
            action="new_message",
            config={"channel_id": "987654321098765432", "ignore_bots": False},
        ),
        reactions=[
            ReactionSpec(
                id="reply_step",
                service="discord",
                reaction="send_message",
                config={"channel_id": "987654321098765432", "content": "Pong"},
            )
        ],
    )
    errors, warnings = validate_workflow_detailed(discord_loop)
    assert errors == []
    assert len(warnings) == 1
    assert warnings[0].code == "POTENTIAL_LOOP_WARNING"
    assert warnings[0].severity == "warning"
    assert warnings[0].node_id == "reply_step"

    # Discord same channel with ignore_bots omitted/True -> no warning
    discord_safe = WorkflowCreateRequest(
        name="Discord safe",
        trigger=TriggerSpec(
            service="discord",
            action="new_message",
            config={"channel_id": "987654321098765432", "ignore_bots": True},
        ),
        reactions=[
            ReactionSpec(
                service="discord",
                reaction="send_message",
                config={"channel_id": "987654321098765432", "content": "Pong"},
            )
        ],
    )
    errors, warnings = validate_workflow_detailed(discord_safe)
    assert errors == []
    assert warnings == []

    # GitHub issue_created + create_issue on same owner/repo (case-insensitive) -> warning
    gh_loop = WorkflowCreateRequest(
        name="GitHub issue loop",
        trigger=TriggerSpec(
            service="github",
            action="issue_created",
            config={"owner": "Crabe-Corp", "repo": "AREA"},
        ),
        reactions=[
            ReactionSpec(
                id="gh_create",
                service="github",
                reaction="create_issue",
                config={"owner": "crabe-corp", "repo": "area", "title": "Mirror {{ trigger.title }}"},
            )
        ],
    )
    errors, warnings = validate_workflow_detailed(gh_loop)
    assert errors == []
    assert len(warnings) == 1
    assert warnings[0].code == "POTENTIAL_LOOP_WARNING"
    assert warnings[0].node_id == "gh_create"


def test_validate_workflow_raises_error_with_structured_issues() -> None:
    bad_wf = WorkflowCreateRequest(
        name="Broken workflow",
        trigger=TriggerSpec(service="github", action="pull_request_opened"),
        reactions=[
            ReactionSpec(
                service="discord",
                reaction="send_message",
                config={"content": "{{ trigger.__class__ }}"},
            )
        ],
    )
    with pytest.raises(WorkflowValidationError) as exc_info:
        validate_workflow(bad_wf)

    assert len(exc_info.value.errors) == 1
    assert len(exc_info.value.issues) == 1
    assert exc_info.value.issues[0].code == "FORBIDDEN_EXPRESSION"


def test_audit_regression_flat_condition_unclosed_template_and_newline() -> None:
    flat_bad = WorkflowCreateRequest(
        name="Flat condition referencing step_1",
        trigger=TriggerSpec(service="github", action="pull_request_opened", config={"owner": "org", "repo": "app"}),
        condition=ConditionSpec(field="step_1.issue_number", operator="gt", value=0),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="github",
                reaction="create_issue",
                config={"owner": "org", "repo": "app", "title": "t"},
            )
        ],
    )
    errors, _ = validate_workflow_detailed(flat_bad)
    assert any(e.code == "UNKNOWN_PLACEHOLDER_KEY" and e.node_id == "condition" for e in errors)

    bypass_wf = WorkflowCreateRequest(
        name="Unclosed template and newline bypass",
        trigger=TriggerSpec(
            service="github",
            action="pull_request_opened",
            config={"owner": "{{ __import__('os') }}", "repo": "app\n"},
        ),
        reactions=[
            ReactionSpec(
                id="step_1",
                service="discord",
                reaction="send_message",
                config={"channel_id": "bad{{", "content": "hi"},
            )
        ],
    )
    errors2, _ = validate_workflow_detailed(bypass_wf)
    codes2 = {e.code for e in errors2}
    assert "INVALID_PARAM_FORMAT" in codes2
    assert "FORBIDDEN_EXPRESSION" in codes2
    assert PURE_PLACEHOLDER_RE.match("{{ trigger.number }}\n") is None
