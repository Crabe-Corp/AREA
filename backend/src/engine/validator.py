import re
from typing import Any

from src.engine.catalog import SERVICE_CATALOG
from src.schemas.workflows import WorkflowCreateRequest

RAW_TEMPLATE_RE = re.compile(r"\{\{(.*?)\}\}", re.DOTALL)
VALID_SCOPE_PATH_RE = re.compile(
    r"^[a-zA-Z][a-zA-Z0-9_]*(?:\.[a-zA-Z][a-zA-Z0-9_]*)*$"
)


class WorkflowValidationError(ValueError):
    """Raised when a workflow definition fails structural or security validation."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("; ".join(errors))


def _validate_scope_path(
    expr: str,
    allowed_trigger_keys: set[str] | None,
    location: str,
    errors: list[str],
) -> None:
    stripped = expr.strip()
    if not VALID_SCOPE_PATH_RE.match(stripped):
        errors.append(f"{location}: invalid expression '{{{{ {stripped} }}}}'")
        return

    parts = stripped.split(".")
    if any(part.startswith("_") for part in parts):
        errors.append(f"{location}: private/dunder segment not allowed in '{stripped}'")
        return

    if parts[0] != "trigger" or len(parts) < 2:
        errors.append(f"{location}: unsupported scope in '{stripped}' (expected 'trigger.<key>')")
        return

    if allowed_trigger_keys is not None and parts[1] not in allowed_trigger_keys:
        errors.append(f"{location}: unknown trigger key '{parts[1]}'")


def _scan_config_placeholders(
    value: Any,
    allowed_trigger_keys: set[str] | None,
    location: str,
    errors: list[str],
) -> None:
    if isinstance(value, str):
        for raw_expr in RAW_TEMPLATE_RE.findall(value):
            _validate_scope_path(raw_expr, allowed_trigger_keys, location, errors)
    elif isinstance(value, list):
        for idx, item in enumerate(value):
            _scan_config_placeholders(item, allowed_trigger_keys, f"{location}[{idx}]", errors)
    elif isinstance(value, dict):
        for key, val in value.items():
            _scan_config_placeholders(val, allowed_trigger_keys, f"{location}.{key}", errors)


def validate_workflow(
    workflow: WorkflowCreateRequest,
    catalog: dict[str, dict[str, Any]] = SERVICE_CATALOG,
) -> None:
    """Validate a workflow creation request against the service catalog."""
    errors: list[str] = []

    trigger_service = workflow.trigger.service
    trigger_action = workflow.trigger.action
    allowed_trigger_keys: set[str] | None = None

    if trigger_service not in catalog:
        errors.append(f"Trigger service '{trigger_service}' does not exist in catalog.")
    else:
        actions = catalog[trigger_service].get("actions", {})
        if trigger_action not in actions:
            errors.append(
                f"Trigger action '{trigger_action}' does not exist for service '{trigger_service}'."
            )
        else:
            allowed_trigger_keys = set(actions[trigger_action])

    if workflow.condition is not None:
        _validate_scope_path(
            workflow.condition.field,
            allowed_trigger_keys,
            "condition.field",
            errors,
        )

    for idx, item in enumerate(workflow.reactions):
        if item.service not in catalog:
            errors.append(
                f"reactions[{idx}]: service '{item.service}' does not exist in catalog."
            )
        elif item.reaction not in catalog[item.service].get("reactions", set()):
            errors.append(
                f"reactions[{idx}]: reaction '{item.reaction}' does not exist for service '{item.service}'."
            )

        _scan_config_placeholders(
            item.config,
            allowed_trigger_keys,
            f"reactions[{idx}].config",
            errors,
        )

    if errors:
        raise WorkflowValidationError(errors)
