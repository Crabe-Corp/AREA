import re
from typing import Any

PLACEHOLDER_RE = re.compile(
    r"\{\{\s*([a-zA-Z][a-zA-Z0-9_]*(?:\.[a-zA-Z][a-zA-Z0-9_]*)*)\s*\}\}"
)


def resolve_path(path: str, context: dict[str, Any]) -> Any:
    """Resolve a dotted scope.key path from the provided context dictionary."""
    current: Any = context
    for part in path.split("."):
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
    """Recursively interpolate {{ scope.key }} placeholders in a config value."""
    if isinstance(value, str):
        return interpolate_str(value, context)
    if isinstance(value, list):
        return [interpolate_config(item, context) for item in value]
    if isinstance(value, dict):
        return {key: interpolate_config(val, context) for key, val in value.items()}
    return value
