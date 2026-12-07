import pytest

from src.engine.interpolator import interpolate_config, interpolate_str, resolve_path
from src.engine.validator import WorkflowValidationError, validate_workflow
from src.schemas.workflows import ConditionSpec, ReactionSpec, TriggerSpec, WorkflowCreateRequest


def test_interpolate_str_and_config() -> None:
    context = {"trigger": {"author": "lucas", "title": "Fix bug", "number": 42}}
    result = interpolate_config(
        {
            "content": "PR #{{ trigger.number }} by {{ trigger.author }}: {{ trigger.title }}",
            "tags": ["{{ trigger.author }}", 123],
        },
        context,
    )
    assert result == {
        "content": "PR #42 by lucas: Fix bug",
        "tags": ["lucas", 123],
    }


def test_interpolator_blocks_dunder_and_missing_keys() -> None:
    with pytest.raises(ValueError, match="Invalid placeholder segment"):
        resolve_path("trigger.__class__", {"trigger": {"__class__": "bad"}})

    with pytest.raises(ValueError, match="Missing placeholder"):
        interpolate_str("Hello {{ trigger.unknown }}", {"trigger": {"author": "lucas"}})


def test_interpolator_never_evaluates_expressions() -> None:
    text = "Test {{ 7 * 7 }} and {{ __import__('os').system('id') }}"
    assert interpolate_str(text, {"trigger": {}}) == text


def test_validate_workflow_valid() -> None:
    wf = WorkflowCreateRequest(
        name="PR -> Discord",
        trigger=TriggerSpec(service="github", action="pull_request_opened"),
        condition=ConditionSpec(field="trigger.branch", operator="eq", value="main"),
        reactions=[
            ReactionSpec(
                service="discord",
                reaction="send_message",
                config={"channel_id": "123", "content": "PR {{ trigger.title }} by {{ trigger.author }}"},
            )
        ],
    )
    validate_workflow(wf)


def test_validate_workflow_rejects_unknown_service_and_ssti() -> None:
    wf = WorkflowCreateRequest(
        name="Bad workflow",
        trigger=TriggerSpec(service="github", action="pull_request_opened"),
        condition=ConditionSpec(field="trigger.nonexistent", operator="eq", value="x"),
        reactions=[
            ReactionSpec(
                service="unknown_svc",
                reaction="do_something",
                config={"content": "Hack {{ 7 * 7 }} and {{ __import__('os') }}"},
            )
        ],
    )
    with pytest.raises(WorkflowValidationError) as exc_info:
        validate_workflow(wf)

    assert len(exc_info.value.errors) >= 4
