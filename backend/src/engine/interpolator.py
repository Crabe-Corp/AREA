import re
from typing import Any

PLACEHOLDER_RE = re.compile(
    r"\{\{\s*([a-zA-Z][a-zA-Z0-9_]*(?:\.[a-zA-Z][a-zA-Z0-9_]*)*)\s*\}\}"
)
PURE_PLACEHOLDER_RE = re.compile(
    r"^\{\{\s*([a-zA-Z][a-zA-Z0-9_]*(?:\.[a-zA-Z][a-zA-Z0-9_]*)*)\s*\}\}\Z"
)


def resolve_path(path: str, context: dict[str, Any]) -> Any:
    """Resolve a dotted scope.key path (trigger.<key> or <node_id>.<key>) from context."""
    current: Any = context
    for part in path.strip().split("."):
        if not part or part.startswith("_"):
            raise ValueError(f"Invalid placeholder segment: {part!r}")
        if not isinstance(current, dict) or part not in current:
            raise ValueError(f"Missing placeholder in context: {path}")
        current = current[part]
    return current


def interpolate_str(text: str, context: dict[str, Any]) -> str:
    """Replace all {{ scope.key }} placeholders in a string safely (no eval)."""
    return PLACEHOLDER_RE.sub(
        lambda match: str(resolve_path(match.group(1), context)),
        text,
    )


def interpolate_config(value: Any, context: dict[str, Any]) -> Any:
    """Recursively interpolate {{ scope.key }} placeholders in a config value.

    A pure placeholder string such as ``"{{ trigger.number }}"`` returns the resolved
    native value directly (preserving int, bool, list, dict, etc.). Strings with
    surrounding text or multiple placeholders fall back to string interpolation.
    """
    if isinstance(value, str):
        pure_match = PURE_PLACEHOLDER_RE.match(value)
        if pure_match is not None:
            return resolve_path(pure_match.group(1), context)
        return interpolate_str(value, context)
    if isinstance(value, list):
        return [interpolate_config(item, context) for item in value]
    if isinstance(value, dict):
        return {key: interpolate_config(val, context) for key, val in value.items()}
    return value
