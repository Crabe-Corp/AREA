import re
from typing import Any

from src.engine.catalog import (
    SERVICE_CATALOG,
    SERVICE_DEFINITIONS,
    ActionDefinition,
    ReactionDefinition,
    ServiceDefinition,
)
from src.engine.condition import SUPPORTED_OPERATORS
from src.engine.policies import MAX_WORKFLOW_NODES
from src.schemas.workflows import ReactionSpec, WorkflowCreateRequest, WorkflowIssue

RAW_TEMPLATE_RE = re.compile(r"\{\{(.*?)\}\}", re.DOTALL)
VALID_SCOPE_PATH_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9_]*(?:\.[a-zA-Z][a-zA-Z0-9_]*)*\Z")
VALID_NODE_ID_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9_]*\Z")
DISCORD_SNOWFLAKE_RE = re.compile(r"^\d{17,22}\Z")
GITHUB_SLUG_RE = re.compile(r"^[A-Za-z0-9_.-]{1,100}\Z")

_CRON_MONTH_NAMES = {
    "JAN": 1,
    "FEB": 2,
    "MAR": 3,
    "APR": 4,
    "MAY": 5,
    "JUN": 6,
    "JUL": 7,
    "AUG": 8,
    "SEP": 9,
    "OCT": 10,
    "NOV": 11,
    "DEC": 12,
}
_CRON_DOW_NAMES = {
    "SUN": 0,
    "MON": 1,
    "TUE": 2,
    "WED": 3,
    "THU": 4,
    "FRI": 5,
    "SAT": 6,
}
_CRON_FIELD_BOUNDS: tuple[tuple[int, int, dict[str, int] | None], ...] = (
    (0, 59, None),
    (0, 23, None),
    (1, 31, None),
    (1, 12, _CRON_MONTH_NAMES),
    (0, 7, _CRON_DOW_NAMES),
)


class WorkflowValidationError(ValueError):
    """Raised when a workflow definition fails structural, catalog, or interpolation validation."""

    def __init__(self, errors: list[str], issues: list[WorkflowIssue] | None = None) -> None:
        self.errors = errors
        self.issues = list(issues) if issues is not None else []
        super().__init__("; ".join(errors))


def _is_dynamic_value(value: Any, *, allow_dynamic: bool = True) -> bool:
    """Return True when dynamic placeholders are allowed and a complete {{ ... }} template is present."""
    return allow_dynamic and isinstance(value, str) and RAW_TEMPLATE_RE.search(value) is not None


def _parse_cron_atom(token: str, min_val: int, max_val: int, names: dict[str, int] | None) -> int | None:
    upper = token.upper()
    if names is not None and upper in names:
        return names[upper]
    if not token.isdigit():
        return None
    parsed = int(token)
    if parsed < min_val or parsed > max_val:
        return None
    return parsed


def _is_valid_cron_field(field: str, min_val: int, max_val: int, names: dict[str, int] | None) -> bool:
    if not field:
        return False
    for segment in field.split(","):
        if not segment:
            return False
        step_parts = segment.split("/")
        if len(step_parts) > 2:
            return False
        base = step_parts[0]
        if len(step_parts) == 2:
            step_str = step_parts[1]
            if not step_str.isdigit() or int(step_str) < 1:
                return False
        if base == "*":
            continue
        if "-" in base:
            range_parts = base.split("-")
            if len(range_parts) != 2:
                return False
            start = _parse_cron_atom(range_parts[0], min_val, max_val, names)
            end = _parse_cron_atom(range_parts[1], min_val, max_val, names)
            if start is None or end is None or start > end:
                return False
            continue
        if _parse_cron_atom(base, min_val, max_val, names) is None:
            return False
    return True


def _is_valid_cron_expression(expr: Any) -> bool:
    """Validate a standard 5-field cron expression (minute hour dom month dow)."""
    if not isinstance(expr, str):
        return False
    fields = expr.strip().split()
    if len(fields) != 5:
        return False
    return all(
        _is_valid_cron_field(field, min_val, max_val, names)
        for field, (min_val, max_val, names) in zip(fields, _CRON_FIELD_BOUNDS, strict=True)
    )


def _is_valid_discord_snowflake(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        value = str(value)
    if not isinstance(value, str):
        return False
    return DISCORD_SNOWFLAKE_RE.match(value) is not None


def _is_valid_github_slug(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    if value in (".", ".."):
        return False
    return GITHUB_SLUG_RE.match(value) is not None


def _is_missing_required(value: Any) -> bool:
    if value is None:
        return True
    return isinstance(value, str) and not value.strip()


def normalize_workflow_node_ids(workflow: WorkflowCreateRequest) -> WorkflowCreateRequest:
    """Return a copy of the workflow with deterministic IDs (step_1, step_2, ...) for unnamed reactions."""
    used_ids: set[str] = set()
    for reaction in workflow.reactions:
        if reaction.id is not None:
            used_ids.add(reaction.id)
    if workflow.condition is not None:
        for reaction in workflow.condition.then_reactions:
            if reaction.id is not None:
                used_ids.add(reaction.id)
        for reaction in workflow.condition.else_reactions:
            if reaction.id is not None:
                used_ids.add(reaction.id)

    counter = 1

    def _next_id() -> str:
        nonlocal counter
        while f"step_{counter}" in used_ids:
            counter += 1
        assigned = f"step_{counter}"
        used_ids.add(assigned)
        counter += 1
        return assigned

    def _assign_list(reactions: list[ReactionSpec]) -> list[ReactionSpec]:
        result: list[ReactionSpec] = []
        for reaction in reactions:
            if reaction.id is None:
                result.append(reaction.model_copy(update={"id": _next_id()}))
            else:
                result.append(reaction.model_copy())
        return result

    normalized_reactions = _assign_list(workflow.reactions)
    normalized_condition = None
    if workflow.condition is not None:
        normalized_then = _assign_list(workflow.condition.then_reactions)
        normalized_else = _assign_list(workflow.condition.else_reactions)
        normalized_condition = workflow.condition.model_copy(
            update={
                "then_reactions": normalized_then,
                "else_reactions": normalized_else,
            }
        )

    return workflow.model_copy(
        update={
            "reactions": normalized_reactions,
            "condition": normalized_condition,
        }
    )


def _validate_scope_path(
    expr: str,
    available_scopes: dict[str, set[str] | None],
    *,
    node_id: str | None,
    field: str,
    errors: list[WorkflowIssue],
) -> None:
    stripped = expr.strip()
    if not stripped:
        errors.append(
            WorkflowIssue(
                code="FORBIDDEN_EXPRESSION",
                layer="interpolation",
                severity="error",
                node_id=node_id,
                field=field,
                message=f"{field}: empty placeholder expression.",
                action_hint="fix_config",
            )
        )
        return

    raw_parts = stripped.split(".")
    if any(part.startswith("_") for part in raw_parts if part):
        errors.append(
            WorkflowIssue(
                code="FORBIDDEN_EXPRESSION",
                layer="interpolation",
                severity="error",
                node_id=node_id,
                field=field,
                message=f"{field}: private/dunder segment not allowed in '{stripped}'.",
                action_hint="fix_config",
            )
        )
        return

    if not VALID_SCOPE_PATH_RE.match(stripped):
        errors.append(
            WorkflowIssue(
                code="FORBIDDEN_EXPRESSION",
                layer="interpolation",
                severity="error",
                node_id=node_id,
                field=field,
                message=f"{field}: invalid expression '{{{{ {stripped} }}}}'.",
                action_hint="fix_config",
            )
        )
        return

    parts = stripped.split(".")
    if len(parts) < 2:
        errors.append(
            WorkflowIssue(
                code="UNKNOWN_PLACEHOLDER_KEY",
                layer="interpolation",
                severity="error",
                node_id=node_id,
                field=field,
                message=f"{field}: incomplete placeholder '{stripped}' (expected '<scope>.<key>').",
                action_hint="fix_config",
            )
        )
        return

    scope, key = parts[0], parts[1]
    if scope not in available_scopes:
        errors.append(
            WorkflowIssue(
                code="UNKNOWN_PLACEHOLDER_KEY",
                layer="interpolation",
                severity="error",
                node_id=node_id,
                field=field,
                message=f"{field}: scope '{scope}' is not available in '{stripped}'.",
                action_hint="fix_config",
            )
        )
        return

    allowed_keys = available_scopes[scope]
    if allowed_keys is not None and key not in allowed_keys:
        errors.append(
            WorkflowIssue(
                code="UNKNOWN_PLACEHOLDER_KEY",
                layer="interpolation",
                severity="error",
                node_id=node_id,
                field=field,
                message=f"{field}: unknown key '{key}' for scope '{scope}'.",
                action_hint="fix_config",
            )
        )


def _scan_config_placeholders(
    value: Any,
    available_scopes: dict[str, set[str] | None],
    *,
    node_id: str | None,
    location: str,
    errors: list[WorkflowIssue],
) -> None:
    if isinstance(value, str):
        remainder = RAW_TEMPLATE_RE.sub("", value)
        if "{{" in remainder or "}}" in remainder:
            errors.append(
                WorkflowIssue(
                    code="FORBIDDEN_EXPRESSION",
                    layer="interpolation",
                    severity="error",
                    node_id=node_id,
                    field=location,
                    message=f"{location}: unmatched template delimiter ('{{{{' or '}}}}').",
                    action_hint="fix_config",
                )
            )
        for raw_expr in RAW_TEMPLATE_RE.findall(value):
            _validate_scope_path(
                raw_expr,
                available_scopes,
                node_id=node_id,
                field=location,
                errors=errors,
            )
    elif isinstance(value, list):
        for idx, item in enumerate(value):
            _scan_config_placeholders(
                item,
                available_scopes,
                node_id=node_id,
                location=f"{location}[{idx}]",
                errors=errors,
            )
    elif isinstance(value, dict):
        for key, val in value.items():
            _scan_config_placeholders(
                val,
                available_scopes,
                node_id=node_id,
                location=f"{location}.{key}",
                errors=errors,
            )


def _validate_static_params(
    *,
    service: str,
    action_or_reaction: str,
    config: dict[str, Any],
    required_params: frozenset[str],
    node_id: str,
    location: str,
    errors: list[WorkflowIssue],
    allow_dynamic: bool = True,
) -> None:
    missing_fields: set[str] = set()
    for param in sorted(required_params):
        if param not in config or _is_missing_required(config[param]):
            missing_fields.add(param)
            errors.append(
                WorkflowIssue(
                    code="MISSING_REQUIRED_PARAM",
                    layer="catalog",
                    severity="error",
                    node_id=node_id,
                    service=service,
                    field=f"{location}.{param}",
                    message=f"{location}: missing required parameter '{param}' for '{service}.{action_or_reaction}'.",
                    action_hint="fix_config",
                )
            )

    if service == "discord" and "channel_id" in config and "channel_id" not in missing_fields:
        channel_val = config["channel_id"]
        if (
            channel_val is not None
            and not _is_dynamic_value(channel_val, allow_dynamic=allow_dynamic)
            and not _is_valid_discord_snowflake(channel_val)
        ):
            errors.append(
                WorkflowIssue(
                    code="INVALID_PARAM_FORMAT",
                    layer="catalog",
                    severity="error",
                    node_id=node_id,
                    service=service,
                    field=f"{location}.channel_id",
                    message=f"{location}.channel_id: expected a 17-22 digit Discord snowflake.",
                    action_hint="fix_config",
                )
            )

    if service == "github":
        for slug_param in ("owner", "repo"):
            if slug_param in config and slug_param not in missing_fields:
                slug_val = config[slug_param]
                if (
                    slug_val is not None
                    and not _is_dynamic_value(slug_val, allow_dynamic=allow_dynamic)
                    and not _is_valid_github_slug(slug_val)
                ):
                    errors.append(
                        WorkflowIssue(
                            code="INVALID_PARAM_FORMAT",
                            layer="catalog",
                            severity="error",
                            node_id=node_id,
                            service=service,
                            field=f"{location}.{slug_param}",
                            message=(
                                f"{location}.{slug_param}: invalid GitHub slug "
                                "(must match ^[A-Za-z0-9_.-]{1,100}$ and not be '.' or '..')."
                            ),
                            action_hint="fix_config",
                        )
                    )

    if service == "schedule" and action_or_reaction == "cron" and "cron" in config and "cron" not in missing_fields:
        cron_val = config["cron"]
        if (
            cron_val is not None
            and not _is_dynamic_value(cron_val, allow_dynamic=allow_dynamic)
            and not _is_valid_cron_expression(cron_val)
        ):
            errors.append(
                WorkflowIssue(
                    code="INVALID_PARAM_FORMAT",
                    layer="catalog",
                    severity="error",
                    node_id=node_id,
                    service=service,
                    field=f"{location}.cron",
                    message=f"{location}.cron: invalid 5-field cron expression '{cron_val}'.",
                    action_hint="fix_config",
                )
            )

    if (
        service == "schedule"
        and action_or_reaction == "interval"
        and "interval_sec" in config
        and "interval_sec" not in missing_fields
    ):
        interval_val = config["interval_sec"]
        if (
            interval_val is not None
            and not _is_dynamic_value(interval_val, allow_dynamic=allow_dynamic)
            and (isinstance(interval_val, bool) or not isinstance(interval_val, int) or interval_val < 10)
        ):
            errors.append(
                WorkflowIssue(
                    code="INVALID_PARAM_FORMAT",
                    layer="catalog",
                    severity="error",
                    node_id=node_id,
                    service=service,
                    field=f"{location}.interval_sec",
                    message=f"{location}.interval_sec: expected an integer >= 10.",
                    action_hint="fix_config",
                )
            )


def _validate_reaction_list(
    reactions: list[ReactionSpec],
    *,
    location_prefix: str,
    service_definitions: dict[str, ServiceDefinition],
    available_scopes: dict[str, set[str] | None],
    strict_params: bool,
    errors: list[WorkflowIssue],
) -> None:
    for idx, reaction in enumerate(reactions):
        node_id = reaction.id or f"{location_prefix}_{idx}"
        location = f"{location_prefix}[{idx}]"
        reaction_def: ReactionDefinition | None = None

        svc_def = service_definitions.get(reaction.service)
        if svc_def is None:
            errors.append(
                WorkflowIssue(
                    code="UNKNOWN_SERVICE",
                    layer="catalog",
                    severity="error",
                    node_id=node_id,
                    service=reaction.service,
                    field=f"{location}.service",
                    message=f"{location}: service '{reaction.service}' does not exist in catalog.",
                    action_hint="fix_config",
                )
            )
        else:
            reaction_def = svc_def.reactions.get(reaction.reaction)
            if reaction_def is None:
                errors.append(
                    WorkflowIssue(
                        code="UNKNOWN_REACTION",
                        layer="catalog",
                        severity="error",
                        node_id=node_id,
                        service=reaction.service,
                        field=f"{location}.reaction",
                        message=(
                            f"{location}: reaction '{reaction.reaction}' does not exist "
                            f"for service '{reaction.service}'."
                        ),
                        action_hint="fix_config",
                    )
                )
            elif strict_params:
                _validate_static_params(
                    service=reaction.service,
                    action_or_reaction=reaction.reaction,
                    config=reaction.config,
                    required_params=reaction_def.required_params,
                    node_id=node_id,
                    location=f"{location}.config",
                    errors=errors,
                )

        _scan_config_placeholders(
            reaction.config,
            available_scopes,
            node_id=node_id,
            location=f"{location}.config",
            errors=errors,
        )

        if (
            reaction_def is not None
            and reaction.id is not None
            and reaction.id != "trigger"
            and VALID_NODE_ID_RE.match(reaction.id)
        ):
            declared_keys = set(reaction_def.output_keys)
            raw_instance_keys = reaction.config.get("output_keys")
            if raw_instance_keys is not None:
                parsed_keys: list[str] = []
                if isinstance(raw_instance_keys, str):
                    parsed_keys = [k.strip() for k in raw_instance_keys.split(",") if k.strip()]
                elif isinstance(raw_instance_keys, list):
                    parsed_keys = [str(k).strip() for k in raw_instance_keys if str(k).strip()]
                else:
                    errors.append(
                        WorkflowIssue(
                            code="INVALID_PARAM_FORMAT",
                            node_id=node_id,
                            field=f"{location}.config.output_keys",
                            message="'output_keys' must be a list of valid identifier strings.",
                        )
                    )
                for key_name in parsed_keys:
                    if not VALID_NODE_ID_RE.match(key_name):
                        errors.append(
                            WorkflowIssue(
                                code="INVALID_PARAM_FORMAT",
                                node_id=node_id,
                                field=f"{location}.config.output_keys",
                                message=f"Declared output key '{key_name}' is not a valid identifier.",
                            )
                        )
                    else:
                        declared_keys.add(key_name)
            available_scopes[reaction.id] = declared_keys


def _check_potential_loops(
    workflow: WorkflowCreateRequest,
    warnings: list[WorkflowIssue],
) -> None:
    trigger = workflow.trigger
    all_reactions: list[tuple[str, ReactionSpec]] = [
        (f"reactions[{idx}]", r) for idx, r in enumerate(workflow.reactions)
    ]
    if workflow.condition is not None:
        all_reactions.extend(
            (f"condition.then_reactions[{idx}]", r) for idx, r in enumerate(workflow.condition.then_reactions)
        )
        all_reactions.extend(
            (f"condition.else_reactions[{idx}]", r) for idx, r in enumerate(workflow.condition.else_reactions)
        )

    if trigger.service == "discord" and trigger.action == "new_message" and trigger.config.get("ignore_bots") is False:
        t_chan = trigger.config.get("channel_id")
        if t_chan is not None and not _is_dynamic_value(t_chan) and str(t_chan).strip():
            t_chan_str = str(t_chan).strip()
            for loc, reaction in all_reactions:
                if reaction.service == "discord" and reaction.reaction == "send_message":
                    r_chan = reaction.config.get("channel_id")
                    if r_chan is not None and not _is_dynamic_value(r_chan) and str(r_chan).strip() == t_chan_str:
                        warnings.append(
                            WorkflowIssue(
                                code="POTENTIAL_LOOP_WARNING",
                                layer="structure",
                                severity="warning",
                                node_id=reaction.id,
                                service="discord",
                                field=f"{loc}.config.channel_id",
                                message=(
                                    f"Potential infinite loop: trigger discord.new_message (ignore_bots=False) "
                                    f"and reaction '{reaction.id}' both target Discord channel '{t_chan_str}'."
                                ),
                                action_hint="fix_config",
                            )
                        )

    if trigger.service == "github" and trigger.action == "issue_created":
        t_owner = trigger.config.get("owner")
        t_repo = trigger.config.get("repo")
        if (
            isinstance(t_owner, str)
            and isinstance(t_repo, str)
            and t_owner.strip()
            and t_repo.strip()
            and not _is_dynamic_value(t_owner)
            and not _is_dynamic_value(t_repo)
        ):
            t_pair = (t_owner.strip().lower(), t_repo.strip().lower())
            for loc, reaction in all_reactions:
                if reaction.service == "github" and reaction.reaction == "create_issue":
                    r_owner = reaction.config.get("owner")
                    r_repo = reaction.config.get("repo")
                    if (
                        isinstance(r_owner, str)
                        and isinstance(r_repo, str)
                        and not _is_dynamic_value(r_owner)
                        and not _is_dynamic_value(r_repo)
                        and (r_owner.strip().lower(), r_repo.strip().lower()) == t_pair
                    ):
                        warnings.append(
                            WorkflowIssue(
                                code="POTENTIAL_LOOP_WARNING",
                                layer="structure",
                                severity="warning",
                                node_id=reaction.id,
                                service="github",
                                field=f"{loc}.config.repo",
                                message=(
                                    f"Potential infinite loop: trigger github.issue_created and reaction "
                                    f"'{reaction.id}' (github.create_issue) both target '{t_owner}/{t_repo}'."
                                ),
                                action_hint="fix_config",
                            )
                        )


def _clone_scopes(scopes: dict[str, set[str] | None]) -> dict[str, set[str] | None]:
    return {key: (set(val) if val is not None else None) for key, val in scopes.items()}


def validate_workflow_detailed(
    workflow: WorkflowCreateRequest,
    service_definitions: dict[str, ServiceDefinition] = SERVICE_DEFINITIONS,
    strict_params: bool = True,
) -> tuple[list[WorkflowIssue], list[WorkflowIssue]]:
    """Run structural, catalog, parameter, interpolation, and loop checks on a workflow.

    Returns a ``(errors, warnings)`` tuple of typed ``WorkflowIssue`` diagnostics.
    """
    errors: list[WorkflowIssue] = []
    warnings: list[WorkflowIssue] = []

    branch_count = 0
    if workflow.condition is not None:
        branch_count = len(workflow.condition.then_reactions) + len(workflow.condition.else_reactions)
    total_nodes = len(workflow.reactions) + branch_count

    if total_nodes < 1:
        errors.append(
            WorkflowIssue(
                code="INVALID_STRUCTURE",
                layer="structure",
                severity="error",
                message="A workflow must contain at least one reaction node.",
                action_hint="fix_config",
            )
        )
    elif total_nodes > MAX_WORKFLOW_NODES:
        errors.append(
            WorkflowIssue(
                code="INVALID_STRUCTURE",
                layer="structure",
                severity="error",
                message=f"Workflow exceeds maximum allowed node count of {MAX_WORKFLOW_NODES} (got {total_nodes}).",
                action_hint="fix_config",
            )
        )

    normalized = normalize_workflow_node_ids(workflow)

    seen_ids: set[str] = set()
    all_nodes: list[tuple[str, ReactionSpec]] = [(f"reactions[{idx}]", r) for idx, r in enumerate(normalized.reactions)]
    if normalized.condition is not None:
        all_nodes.extend(
            (f"condition.then_reactions[{idx}]", r) for idx, r in enumerate(normalized.condition.then_reactions)
        )
        all_nodes.extend(
            (f"condition.else_reactions[{idx}]", r) for idx, r in enumerate(normalized.condition.else_reactions)
        )

    for loc, node in all_nodes:
        node_id = node.id or ""
        if node_id == "trigger":
            errors.append(
                WorkflowIssue(
                    code="INVALID_STRUCTURE",
                    layer="structure",
                    severity="error",
                    node_id=node_id,
                    field=f"{loc}.id",
                    message=f"{loc}.id: 'trigger' is a reserved scope name and cannot be used as a node ID.",
                    action_hint="fix_config",
                )
            )
        elif not VALID_NODE_ID_RE.match(node_id):
            errors.append(
                WorkflowIssue(
                    code="INVALID_STRUCTURE",
                    layer="structure",
                    severity="error",
                    node_id=node_id,
                    field=f"{loc}.id",
                    message=f"{loc}.id: invalid node identifier '{node_id}' (must match ^[a-zA-Z][a-zA-Z0-9_]*$).",
                    action_hint="fix_config",
                )
            )
        elif node_id in seen_ids:
            errors.append(
                WorkflowIssue(
                    code="INVALID_STRUCTURE",
                    layer="structure",
                    severity="error",
                    node_id=node_id,
                    field=f"{loc}.id",
                    message=f"{loc}.id: duplicate reaction node ID '{node_id}'.",
                    action_hint="fix_config",
                )
            )
        else:
            seen_ids.add(node_id)

    trigger_service = normalized.trigger.service
    trigger_action = normalized.trigger.action
    trigger_action_def: ActionDefinition | None = None

    trigger_svc_def = service_definitions.get(trigger_service)
    if trigger_svc_def is None:
        errors.append(
            WorkflowIssue(
                code="UNKNOWN_SERVICE",
                layer="catalog",
                severity="error",
                node_id="trigger",
                service=trigger_service,
                field="trigger.service",
                message=f"Trigger service '{trigger_service}' does not exist in catalog.",
                action_hint="fix_config",
            )
        )
    else:
        trigger_action_def = trigger_svc_def.actions.get(trigger_action)
        if trigger_action_def is None:
            errors.append(
                WorkflowIssue(
                    code="UNKNOWN_ACTION",
                    layer="catalog",
                    severity="error",
                    node_id="trigger",
                    service=trigger_service,
                    field="trigger.action",
                    message=f"Trigger action '{trigger_action}' does not exist for service '{trigger_service}'.",
                    action_hint="fix_config",
                )
            )
        elif strict_params:
            _validate_static_params(
                service=trigger_service,
                action_or_reaction=trigger_action,
                config=normalized.trigger.config,
                required_params=trigger_action_def.required_params,
                node_id="trigger",
                location="trigger.config",
                errors=errors,
                allow_dynamic=False,
            )

    trigger_keys: set[str] | None = set(trigger_action_def.output_keys) if trigger_action_def is not None else None
    for idx, extra_trig in enumerate(normalized.extra_triggers):
        extra_svc = service_definitions.get(extra_trig.service)
        if extra_svc is None:
            errors.append(
                WorkflowIssue(
                    code="UNKNOWN_SERVICE",
                    layer="catalog",
                    severity="error",
                    node_id=f"extra_trigger_{idx}",
                    service=extra_trig.service,
                    field=f"extra_triggers[{idx}].service",
                    message=f"Extra trigger service '{extra_trig.service}' does not exist in catalog.",
                    action_hint="fix_config",
                )
            )
            continue
        extra_act = extra_svc.actions.get(extra_trig.action)
        if extra_act is None:
            errors.append(
                WorkflowIssue(
                    code="UNKNOWN_ACTION",
                    layer="catalog",
                    severity="error",
                    node_id=f"extra_trigger_{idx}",
                    service=extra_trig.service,
                    field=f"extra_triggers[{idx}].action",
                    message=(
                        f"Extra trigger action '{extra_trig.action}' does not exist for service '{extra_trig.service}'."
                    ),
                    action_hint="fix_config",
                )
            )
            continue
        if strict_params:
            _validate_static_params(
                service=extra_trig.service,
                action_or_reaction=extra_trig.action,
                config=extra_trig.config,
                required_params=extra_act.required_params,
                node_id=f"extra_trigger_{idx}",
                location=f"extra_triggers[{idx}].config",
                errors=errors,
                allow_dynamic=False,
            )
        if trigger_keys is not None:
            trigger_keys.update(extra_act.output_keys)

    available_scopes: dict[str, set[str] | None] = {"trigger": trigger_keys}

    has_branches = normalized.condition is not None and bool(
        normalized.condition.then_reactions or normalized.condition.else_reactions
    )

    if normalized.condition is not None and not has_branches:
        if normalized.condition.operator not in SUPPORTED_OPERATORS:
            errors.append(
                WorkflowIssue(
                    code="INVALID_STRUCTURE",
                    layer="structure",
                    severity="error",
                    node_id="condition",
                    field="condition.operator",
                    message=f"condition.operator: unsupported operator '{normalized.condition.operator}'.",
                    action_hint="fix_config",
                )
            )

        _validate_scope_path(
            normalized.condition.field,
            available_scopes,
            node_id="condition",
            field="condition.field",
            errors=errors,
        )

    _validate_reaction_list(
        normalized.reactions,
        location_prefix="reactions",
        service_definitions=service_definitions,
        available_scopes=available_scopes,
        strict_params=strict_params,
        errors=errors,
    )

    if normalized.condition is not None and has_branches:
        if normalized.condition.operator not in SUPPORTED_OPERATORS:
            errors.append(
                WorkflowIssue(
                    code="INVALID_STRUCTURE",
                    layer="structure",
                    severity="error",
                    node_id="condition",
                    field="condition.operator",
                    message=f"condition.operator: unsupported operator '{normalized.condition.operator}'.",
                    action_hint="fix_config",
                )
            )

        _validate_scope_path(
            normalized.condition.field,
            available_scopes,
            node_id="condition",
            field="condition.field",
            errors=errors,
        )

        then_scopes = _clone_scopes(available_scopes)
        _validate_reaction_list(
            normalized.condition.then_reactions,
            location_prefix="condition.then_reactions",
            service_definitions=service_definitions,
            available_scopes=then_scopes,
            strict_params=strict_params,
            errors=errors,
        )

        else_scopes = _clone_scopes(available_scopes)
        _validate_reaction_list(
            normalized.condition.else_reactions,
            location_prefix="condition.else_reactions",
            service_definitions=service_definitions,
            available_scopes=else_scopes,
            strict_params=strict_params,
            errors=errors,
        )

    _check_potential_loops(normalized, warnings)
    return errors, warnings


def _catalog_to_service_definitions(catalog: dict[str, dict[str, Any]]) -> dict[str, ServiceDefinition]:
    """Convert legacy SERVICE_CATALOG mapping into ServiceDefinition entries."""
    definitions: dict[str, ServiceDefinition] = {}
    for svc_name, entry in catalog.items():
        actions = {
            act_name: ActionDefinition(
                name=act_name,
                description="",
                output_keys=frozenset(output_keys),
            )
            for act_name, output_keys in entry.get("actions", {}).items()
        }
        reaction_outputs = entry.get("reaction_outputs", {})
        reactions = {
            react_name: ReactionDefinition(
                name=react_name,
                description="",
                output_keys=frozenset(reaction_outputs.get(react_name, ())),
            )
            for react_name in entry.get("reactions", set())
        }
        definitions[svc_name] = ServiceDefinition(
            name=svc_name,
            display_name=svc_name,
            auth_type="none",
            actions=actions,
            reactions=reactions,
        )
    return definitions


def validate_workflow(
    workflow: WorkflowCreateRequest,
    catalog: dict[str, dict[str, Any]] = SERVICE_CATALOG,
) -> None:
    """Validate a workflow creation request against the service catalog (backward-compatible)."""
    defs = SERVICE_DEFINITIONS if catalog is SERVICE_CATALOG else _catalog_to_service_definitions(catalog)
    errors, _warnings = validate_workflow_detailed(
        workflow,
        service_definitions=defs,
        strict_params=False,
    )
    if errors:
        raise WorkflowValidationError([issue.message for issue in errors], issues=errors)
