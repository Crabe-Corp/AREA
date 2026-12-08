import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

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


@dataclass(frozen=True)
class NormalizedTriggerEvent:
    """Internal normalized event emitted by connectors, webhooks, or internal schedule triggers."""

    event_id: str
    event_hash: str
    payload: dict[str, Any]


@dataclass(frozen=True)
class SchedulePollResult:
    """Result of evaluating an internal schedule.interval or schedule.cron trigger."""

    events: list[NormalizedTriggerEvent]
    next_cursor: str | None
    last_event_hash: str | None


def _parse_atom(token: str, min_val: int, max_val: int, names: dict[str, int] | None) -> int:
    upper = token.upper()
    if names is not None and upper in names:
        return names[upper]
    value = int(token)
    if value < min_val or value > max_val:
        raise ValueError(f"Cron atom '{token}' out of range [{min_val}, {max_val}].")
    return value


def _expand_cron_field(
    field: str,
    min_val: int,
    max_val: int,
    names: dict[str, int] | None = None,
    *,
    normalize_sunday: bool = False,
) -> set[int]:
    values: set[int] = set()
    for segment in field.split(","):
        step = 1
        base = segment
        if "/" in segment:
            base, step_str = segment.split("/", 1)
            step = int(step_str)
            if step < 1:
                raise ValueError(f"Invalid cron step '{step_str}'.")

        if base == "*":
            start, end = min_val, max_val
        elif "-" in base:
            start_s, end_s = base.split("-", 1)
            start = _parse_atom(start_s, min_val, max_val, names)
            end = _parse_atom(end_s, min_val, max_val, names)
            if start > end:
                raise ValueError(f"Invalid cron range '{base}'.")
        else:
            start = _parse_atom(base, min_val, max_val, names)
            end = max_val if "/" in segment else start

        for candidate in range(start, end + 1, step):
            values.add(0 if (normalize_sunday and candidate == 7) else candidate)
    return values


def cron_matches(expr: str, dt: datetime) -> bool:
    """Return True if `dt` (to minute precision) matches a standard 5-field cron expression."""
    fields = expr.strip().split()
    if len(fields) != 5:
        raise ValueError(f"Cron expression must have 5 fields, got {len(fields)}.")

    minute_set = _expand_cron_field(fields[0], 0, 59)
    hour_set = _expand_cron_field(fields[1], 0, 23)
    dom_set = _expand_cron_field(fields[2], 1, 31)
    month_set = _expand_cron_field(fields[3], 1, 12, _CRON_MONTH_NAMES)
    dow_set = _expand_cron_field(fields[4], 0, 7, _CRON_DOW_NAMES, normalize_sunday=True)

    if dt.minute not in minute_set or dt.hour not in hour_set or dt.month not in month_set:
        return False

    # Python weekday(): Monday=0..Sunday=6 -> Cron DOW: Sunday=0, Monday=1..Saturday=6
    cron_dow = (dt.weekday() + 1) % 7
    dom_wildcard = fields[2] == "*"
    dow_wildcard = fields[4] == "*"

    if dom_wildcard and dow_wildcard:
        return True
    if dom_wildcard:
        return cron_dow in dow_set
    if dow_wildcard:
        return dt.day in dom_set
    return dt.day in dom_set or cron_dow in dow_set


def _compute_schedule_hash(action_name: str, hook_id: UUID, slot_id: str) -> str:
    raw = f"schedule:{action_name}:{hook_id}:{slot_id}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def evaluate_schedule_action(
    *,
    hook_id: UUID,
    action_name: str,
    config: dict[str, Any],
    cursor: str | None,
    now: datetime | None = None,
) -> SchedulePollResult:
    """Evaluate internal `schedule.interval` or `schedule.cron` trigger deterministically."""
    utc_now = (now or datetime.now(UTC)).astimezone(UTC)

    if action_name == "interval":
        raw_interval = config.get("interval_sec", 60)
        interval_sec = max(10, int(raw_interval))
        slot = int(utc_now.timestamp()) // interval_sec
        slot_id = f"interval:{slot}"
        if cursor == slot_id:
            return SchedulePollResult(events=[], next_cursor=cursor, last_event_hash=None)

        event_hash = _compute_schedule_hash("interval", hook_id, slot_id)
        event = NormalizedTriggerEvent(
            event_id=slot_id,
            event_hash=event_hash,
            payload={
                "triggered_at": utc_now.isoformat(),
                "interval_sec": interval_sec,
                "run_id": f"interval-{slot}",
            },
        )
        return SchedulePollResult(events=[event], next_cursor=slot_id, last_event_hash=event_hash)

    if action_name == "cron":
        cron_expr = str(config.get("cron", "")).strip()
        tz_name = str(config.get("timezone") or "UTC").strip()
        try:
            tz = ZoneInfo(tz_name)
        except ZoneInfoNotFoundError:
            tz = ZoneInfo("UTC")
            tz_name = "UTC"

        local_now = utc_now.astimezone(tz)
        minute_slot = local_now.replace(second=0, microsecond=0).isoformat()
        slot_id = f"cron:{minute_slot}"

        if not cron_matches(cron_expr, local_now) or cursor == slot_id:
            return SchedulePollResult(events=[], next_cursor=cursor, last_event_hash=None)

        event_hash = _compute_schedule_hash("cron", hook_id, slot_id)
        event = NormalizedTriggerEvent(
            event_id=slot_id,
            event_hash=event_hash,
            payload={
                "triggered_at": local_now.isoformat(),
                "cron": cron_expr,
                "timezone": tz_name,
                "run_id": f"cron-{minute_slot}",
            },
        )
        return SchedulePollResult(events=[event], next_cursor=slot_id, last_event_hash=event_hash)

    raise ValueError(f"Unsupported schedule action '{action_name}'.")
