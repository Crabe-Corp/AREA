import re
from collections.abc import Callable
from dataclasses import dataclass

_PEM_KEY_RE = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----",
    re.MULTILINE,
)
_BEARER_TOKEN_RE = re.compile(r"(?i)\b(Bearer\s+)([A-Za-z0-9._~+/=-]{12,})")
_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b")
_API_KEY_RE = re.compile(
    r"\b(?:"
    r"sk-ant-[A-Za-z0-9_-]{12,}"
    r"|sk-proj-[A-Za-z0-9_-]{12,}"
    r"|sk-[A-Za-z0-9_-]{16,}"
    r"|AIza[0-9A-Za-z_-]{20,}"
    r"|gh[pousr]_[A-Za-z0-9]{16,}"
    r"|github_pat_[A-Za-z0-9_]{20,}"
    r"|xox[abprs]-[A-Za-z0-9-]{10,}"
    r"|AKIA[0-9A-Z]{16}"
    r"|gsk_[A-Za-z0-9]{16,}"
    r"|ntn_[A-Za-z0-9]{16,}"
    r"|hf_[A-Za-z0-9]{16,}"
    r"|secret_[A-Za-z0-9]{16,}"
    r")\b"
)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){3,7}(?:[ ]?[A-Z0-9]{1,3})?\b")
_CREDIT_CARD_RE = re.compile(r"(?<!\d)(?:\d[ -]?){13,18}\d(?!\d)")
_FR_SSN_RE = re.compile(
    r"(?<!\d)[12][ .-]?\d{2}[ .-]?(?:0[1-9]|1[0-2]|20|62)[ .-]?[0-9ABab]{2}[ .-]?\d{3}[ .-]?\d{3}(?:[ .-]?\d{2})?(?!\d)"
)
_US_SSN_RE = re.compile(r"(?<!\d)(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}(?!\d)")
_PHONE_INTL_RE = re.compile(
    r"(?<![A-Za-z0-9+])"
    r"\+(?:[1-9]\d{0,2})[\s.-]?(?:\(\d{1,4}\)[\s.-]?)?(?:\d[\s.-]?){7,12}\d"
    r"(?![A-Za-z0-9])"
)
_PHONE_FR_RE = re.compile(r"(?<!\d)0[1-9](?:[\s.-]?\d{2}){4}(?!\d)")
_PHONE_US_PAREN_RE = re.compile(r"(?<!\d)\(\d{3}\)[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)")
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2})?")


def _luhn_valid(digits: str) -> bool:
    if not digits.isdigit() or not (13 <= len(digits) <= 19):
        return False
    total = 0
    for idx, ch in enumerate(reversed(digits)):
        num = int(ch)
        if idx % 2 == 1:
            num *= 2
            if num > 9:
                num -= 9
        total += num
    return total % 10 == 0


def _is_valid_credit_card(candidate: str) -> bool:
    if _ISO_DATE_RE.match(candidate.strip()):
        return False
    # Require separators when length >= 17 to avoid matching 18-digit Discord snowflake IDs
    digits = re.sub(r"\D", "", candidate)
    has_sep = any(ch in candidate for ch in (" ", "-"))
    if len(digits) >= 17 and not has_sep:
        return False
    return _luhn_valid(digits)


def _is_valid_iban(candidate: str) -> bool:
    compact = candidate.replace(" ", "")
    return 15 <= len(compact) <= 34


def _is_valid_fr_ssn(candidate: str) -> bool:
    digits = re.sub(r"[^0-9A-Za-z]", "", candidate)
    return len(digits) in (13, 15)


def _is_valid_phone_intl(candidate: str) -> bool:
    digits = re.sub(r"\D", "", candidate)
    return 8 <= len(digits) <= 15


_PII_RULES: tuple[tuple[str, re.Pattern[str], Callable[[str], bool] | None, int], ...] = (
    ("PEM_KEY", _PEM_KEY_RE, None, 0),
    ("TOKEN", _BEARER_TOKEN_RE, None, 2),
    ("JWT", _JWT_RE, None, 0),
    ("TOKEN", _API_KEY_RE, None, 0),
    ("EMAIL", _EMAIL_RE, None, 0),
    ("IBAN", _IBAN_RE, _is_valid_iban, 0),
    ("CARD", _CREDIT_CARD_RE, _is_valid_credit_card, 0),
    ("SSN", _FR_SSN_RE, _is_valid_fr_ssn, 0),
    ("SSN", _US_SSN_RE, None, 0),
    ("PHONE", _PHONE_INTL_RE, _is_valid_phone_intl, 0),
    ("PHONE", _PHONE_FR_RE, None, 0),
    ("PHONE", _PHONE_US_PAREN_RE, None, 0),
)


@dataclass(frozen=True)
class PIIMaskResult:
    """Result of masking PII in a text with an ephemeral reversible placeholder map."""

    masked_text: str
    mapping: dict[str, str]
    counts: dict[str, int]

    @property
    def has_pii(self) -> bool:
        return bool(self.mapping)

    def unmask(self, text: str) -> str:
        """Restore masked placeholders inside text using this session's mapping."""
        return unmask_pii(text, self.mapping)


class PIIMasker:
    """Stateful session masker keeping placeholders consistent across related strings.

    Mapping MUST remain strictly in-memory for the active request and NEVER be written
    to Redis cache, request previews, or EXECUTION_LOGS.
    """

    def __init__(self) -> None:
        self._forward: dict[str, str] = {}
        self._reverse: dict[str, str] = {}
        self._counters: dict[str, int] = {}

    def _placeholder_for(self, kind: str, raw_value: str) -> str:
        existing = self._forward.get(raw_value)
        if existing is not None:
            return existing
        index = self._counters.get(kind, 0) + 1
        self._counters[kind] = index
        placeholder = f"[{kind}_{index}]"
        self._forward[raw_value] = placeholder
        self._reverse[placeholder] = raw_value
        return placeholder

    def mask(self, text: str) -> str:
        """Replace detected PII entities in text with deterministic reversible placeholders."""
        if not text:
            return text
        masked = text
        for kind, pattern, validator, group_idx in _PII_RULES:

            def _replace(
                match: re.Match[str],
                _kind: str = kind,
                _validator: Callable[[str], bool] | None = validator,
                _group_idx: int = group_idx,
            ) -> str:
                raw_value = match.group(_group_idx)
                if _validator is not None and not _validator(raw_value):
                    return match.group(0)
                placeholder = self._placeholder_for(_kind, raw_value)
                if _group_idx == 0:
                    return placeholder
                return f"{match.group(1)}{placeholder}"

            masked = pattern.sub(_replace, masked)
        return masked

    def mapping(self) -> dict[str, str]:
        """Return a shallow copy of placeholder -> original value pairs."""
        return dict(self._reverse)

    def counts(self) -> dict[str, int]:
        """Return entity counts by PII category."""
        return dict(self._counters)

    def unmask(self, text: str) -> str:
        """Restore placeholders belonging to this masking session."""
        return unmask_pii(text, self._reverse)


def mask_pii(text: str) -> PIIMaskResult:
    """Mask PII in a single string and return masked text plus reversible mapping."""
    masker = PIIMasker()
    masked = masker.mask(text)
    return PIIMaskResult(masked_text=masked, mapping=masker.mapping(), counts=masker.counts())


def unmask_pii(text: str, mapping: dict[str, str]) -> str:
    """Replace placeholders in text with original values from mapping."""
    if not text or not mapping:
        return text
    restored = text
    for placeholder, raw_value in mapping.items():
        if placeholder in restored:
            restored = restored.replace(placeholder, raw_value)
    return restored


def redact_pii_text(text: str) -> str:
    """One-way redaction helper for logs (never returns the original mapping)."""
    if not text:
        return text
    return PIIMasker().mask(text)
