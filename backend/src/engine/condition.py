import math
from dataclasses import dataclass
from typing import Any

from src.engine.interpolator import resolve_path
from src.schemas.workflows import ConditionSpec

SUPPORTED_OPERATORS = frozenset(
    {
        "eq",
        "neq",
        "contains",
        "not_contains",
        "gt",
        "lt",
        "exists",
        "is_empty",
    }
)


class ConditionEvaluationError(ValueError):
    """Raised when a workflow condition cannot be evaluated safely."""


@dataclass(frozen=True)
class ConditionOutcome:
    """Deterministic outcome of evaluating a workflow IF/ELSE condition."""

    matched: bool
    field: str
    operator: str
    actual_value: Any
    expected_value: Any


def _resolve_condition_field(field: str, context: dict[str, Any]) -> tuple[bool, Any]:
    """Resolve a condition field path, distinguishing missing keys from forbidden segments."""
    try:
        return True, resolve_path(field, context)
    except ValueError as exc:
        if str(exc).startswith("Invalid placeholder segment"):
            raise ConditionEvaluationError(str(exc)) from exc
        return False, None


def _values_equal(actual: Any, expected: Any) -> bool:
    """Exact equality comparison avoiding Python's bool-as-int quirk (True == 1)."""
    if isinstance(actual, bool) != isinstance(expected, bool):
        return False
    return bool(actual == expected)


def _evaluate_contains(actual: Any, expected: Any) -> bool:
    """Evaluate substring or collection membership deterministically."""
    if actual is None:
        return False
    if isinstance(actual, str):
        if expected is None:
            return False
        return str(expected) in actual
    if isinstance(actual, (list, tuple, set, frozenset)):
        return any(_values_equal(item, expected) for item in actual)
    if isinstance(actual, dict):
        return any(_values_equal(key, expected) for key in actual)
    raise ConditionEvaluationError(
        f"Operator 'contains' requires a string or collection, got {type(actual).__name__}."
    )


def _to_finite_float(value: Any, label: str) -> float:
    """Safely convert a numeric value (never bool) to a finite float."""
    if isinstance(value, bool) or value is None:
        raise ConditionEvaluationError(
            f"Numeric comparison requires a non-boolean number for {label}, got {type(value).__name__}."
        )
    try:
        numeric = float(value)
    except (TypeError, ValueError) as exc:
        raise ConditionEvaluationError(
            f"Numeric comparison failed to convert {label} value {value!r} to float."
        ) from exc
    if math.isnan(numeric) or math.isinf(numeric):
        raise ConditionEvaluationError(
            f"Numeric comparison requires a finite number for {label}, got {value!r}."
        )
    return numeric


def _is_empty_value(found: bool, value: Any) -> bool:
    """Return True for missing, None, empty str, empty list/tuple/set, or empty dict."""
    if not found or value is None:
        return True
    if isinstance(value, (str, list, dict, set, tuple, frozenset)):
        return len(value) == 0
    return False


def evaluate_condition(condition: ConditionSpec, context: dict[str, Any]) -> ConditionOutcome:
    """Evaluate a ConditionSpec against the workflow execution context without eval."""
    operator = condition.operator
    if operator not in SUPPORTED_OPERATORS:
        raise ConditionEvaluationError(f"Unsupported condition operator: {operator!r}")

    found, actual = _resolve_condition_field(condition.field, context)

    if operator == "exists":
        matched = found and actual is not None
        return ConditionOutcome(
            matched=matched,
            field=condition.field,
            operator=operator,
            actual_value=actual,
            expected_value=condition.value,
        )

    if operator == "is_empty":
        matched = _is_empty_value(found, actual)
        return ConditionOutcome(
            matched=matched,
            field=condition.field,
            operator=operator,
            actual_value=actual,
            expected_value=condition.value,
        )

    if not found:
        raise ConditionEvaluationError(f"Missing placeholder in context: {condition.field}")

    expected = condition.value
    if operator == "eq":
        matched = _values_equal(actual, expected)
    elif operator == "neq":
        matched = not _values_equal(actual, expected)
    elif operator == "contains":
        matched = _evaluate_contains(actual, expected)
    elif operator == "not_contains":
        matched = not _evaluate_contains(actual, expected)
    elif operator == "gt":
        matched = _to_finite_float(actual, "actual") > _to_finite_float(expected, "expected")
    elif operator == "lt":
        matched = _to_finite_float(actual, "actual") < _to_finite_float(expected, "expected")
    else:
        raise ConditionEvaluationError(f"Unsupported condition operator: {operator!r}")

    return ConditionOutcome(
        matched=matched,
        field=condition.field,
        operator=operator,
        actual_value=actual,
        expected_value=expected,
    )
