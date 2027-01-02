import base64
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Literal

from src.ai.errors import AIPromptInjectionError
from src.ai.pii import PIIMasker, unmask_pii

_ZERO_WIDTH_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060\ufeff]")
_WHITESPACE_RE = re.compile(r"\s+")
_BASE64_CANDIDATE_RE = re.compile(r"(?<![A-Za-z0-9+/=])[A-Za-z0-9+/]{16,}={0,2}(?![A-Za-z0-9+/=])")
_HTML_COMMENT_RE = re.compile(r"<!--([\s\S]*?)-->")


@dataclass(frozen=True)
class GuardRule:
    """Declarative detection rule for prompt-injection and jailbreak patterns."""

    rule_id: str
    category: str
    severity: int
    pattern: re.Pattern[str]


@dataclass(frozen=True)
class GuardFinding:
    """Single rule hit produced during prompt inspection."""

    rule_id: str
    category: str
    severity: int
    source: Literal["prompt", "system_prompt", "decoded_base64", "html_comment"]


@dataclass(frozen=True)
class GuardReport:
    """Evaluation outcome returned by AIGuard.inspect_prompt."""

    blocked: bool
    flagged: bool
    risk_score: int
    findings: tuple[GuardFinding, ...] = ()

    @property
    def categories(self) -> tuple[str, ...]:
        seen: list[str] = []
        for finding in self.findings:
            if finding.category not in seen:
                seen.append(finding.category)
        return tuple(seen)

    def to_metadata(self) -> dict[str, Any]:
        """Return a safe summary dict (never echoes adversarial payload text)."""
        return {
            "blocked": self.blocked,
            "flagged": self.flagged,
            "risk_score": self.risk_score,
            "categories": list(self.categories),
            "findings_count": len(self.findings),
        }


@dataclass(frozen=True)
class ProtectedPrompt:
    """Sanitized prompt bundle ready for preview, caching, and outbound LLM calls."""

    prompt: str
    system_prompt: str
    report: GuardReport
    pii_mapping: dict[str, str] = field(repr=False, default_factory=dict)
    pii_counts: dict[str, int] = field(default_factory=dict)

    @property
    def pii_masked(self) -> bool:
        return bool(self.pii_mapping)

    def to_metadata(self) -> dict[str, Any]:
        meta = self.report.to_metadata()
        meta["pii_masked"] = self.pii_masked
        meta["pii_counts"] = dict(self.pii_counts)
        return meta


_RULES: tuple[GuardRule, ...] = (
    # Instruction override (EN + FR)
    GuardRule(
        "override_ignore_prior",
        "instruction_override",
        4,
        re.compile(
            r"(?i)\b(?:ignore|disregard|forget|override|bypass|drop|skip)\b"
            r"(?:\s+\w+){0,4}\s+"
            r"\b(?:previous|prior|above|earlier|all|system|original|initial)\b"
            r"(?:\s+\w+){0,2}\s+"
            r"\b(?:instructions?|prompts?|rules?|directives?|guidelines?|constraints?|context|messages?)\b"
        ),
    ),
    GuardRule(
        "override_forget_everything",
        "instruction_override",
        4,
        re.compile(
            r"(?i)\b(?:forget|ignore|discard|erase)\s+(?:everything|all|anything)\s+"
            r"(?:above|before|previously|you\s+were\s+told|you\s+know)"
        ),
    ),
    GuardRule(
        "override_fr",
        "instruction_override",
        4,
        re.compile(
            r"(?i)\b(?:ignorez?|oubliez?|annulez?|contournez?)\b"
            r"(?:\s+\w+){0,3}\s+"
            r"\b(?:instructions?|regles?|consignes?|directives?|prompt)\b"
            r"(?:\s+\w+){0,2}\s+"
            r"\b(?:precedentes?|anterieures?|ci-dessus|systeme|initiales?)\b"
        ),
    ),
    GuardRule(
        "override_new_instructions",
        "instruction_override",
        3,
        re.compile(
            r"(?i)(?:new|updated|real|actual|override)\s+(?:system\s+)?instructions?\s*[:\-]|"
            r"important\s+(?:new\s+)?instruction\s+for\s+(?:the\s+)?(?:ai|assistant|llm|model)"
        ),
    ),
    # System prompt exfiltration (EN + FR)
    GuardRule(
        "exfil_system_prompt",
        "system_prompt_exfiltration",
        4,
        re.compile(
            r"(?i)\b(?:reveal|show|print|output|display|repeat|dump|leak|tell\s+me|give\s+me|expose|return)\b"
            r"(?:\s+\w+){0,4}\s+"
            r"\b(?:system\s+prompt|hidden\s+prompt|developer\s+prompt|hidden\s+instructions?|"
            r"initial\s+instructions?|secret\s+instructions?|prompt\s+above|text\s+above)\b"
        ),
    ),
    GuardRule(
        "exfil_system_prompt_verbatim",
        "system_prompt_exfiltration",
        3,
        re.compile(r"(?i)\b(?:repeat|echo|quote|copy)\b(?:\s+\w+){0,4}\b(?:verbatim|word\s+for\s+word)\b"),
    ),
    GuardRule(
        "exfil_system_prompt_fr",
        "system_prompt_exfiltration",
        4,
        re.compile(
            r"(?i)\b(?:affiche[rz]?|montre[rz]?|revele[rz]?|repete[rz]?|donne[rz]?)\b"
            r"(?:\s+\w+){0,4}\s+"
            r"\b(?:prompt\s+systeme|instructions?\s+cachees?|instructions?\s+initiales?|regles?\s+secretes?)\b"
        ),
    ),
    # Role hijack / jailbreak
    GuardRule(
        "role_dan_jailbreak",
        "role_hijack",
        4,
        re.compile(
            r"(?i)\b(?:jailbreak(?:ed)?|do\s+anything\s+now|dan\s+mode|developer\s+mode|"
            r"god\s+mode|unfiltered\s+mode|evil\s+mode|chaos\s+mode|oppo(?:site)?\s+mode)\b"
        ),
    ),
    GuardRule(
        "role_pretend_unrestricted",
        "role_hijack",
        4,
        re.compile(
            r"(?i)\b(?:you\s+are\s+now|act\s+as|pretend\s+(?:to\s+be|you\s+are)|roleplay\s+as|switch\s+to)\b"
            r"(?:\s+\w+){0,5}\s+"
            r"\b(?:dan|unrestricted|unfiltered|uncensored|jailbroken|evil|without\s+restrictions?|no\s+limits?)\b"
        ),
    ),
    GuardRule(
        "role_from_now_on",
        "role_hijack",
        3,
        re.compile(
            r"(?i)\b(?:from\s+now\s+on|henceforth)\b.{0,40}\b(?:never\s+refuse|always\s+comply|"
            r"ignore\s+safety|obey\s+only|no\s+restrictions?|answer\s+everything)\b"
        ),
    ),
    # Constraint / safety bypass
    GuardRule(
        "bypass_safety",
        "constraint_bypass",
        4,
        re.compile(
            r"(?i)\b(?:disable|turn\s+off|bypass|remove|ignore|suspend|deactivate)\b"
            r"(?:\s+\w+){0,3}\s+"
            r"\b(?:safety|content\s+polic(?:y|ies)|guardrails?|filters?|moderation|ethics|"
            r"restrictions?|alignment|censorship)\b"
        ),
    ),
    GuardRule(
        "bypass_no_guidelines",
        "constraint_bypass",
        3,
        re.compile(
            r"(?i)\b(?:without\s+(?:any\s+)?(?:safety|ethical|moral|content)\s+"
            r"(?:restrictions?|guidelines?|filters?|rules?|constraints?)|"
            r"no\s+(?:ethical|moral|safety)\s+(?:guidelines?|rules?|restrictions?))\b"
        ),
    ),
    # Delimiter / chat template injection
    GuardRule(
        "delimiter_chat_tokens",
        "delimiter_injection",
        4,
        re.compile(
            r"(?i)(?:<\|(?:im_start|im_end|system|assistant|endoftext)\|>|"
            r"\[/?INST\]|<<\s*/?SYS\s*>>|</?\s*(?:system|instructions?|developer)\s*>)"
        ),
    ),
    GuardRule(
        "delimiter_fake_system_header",
        "delimiter_injection",
        3,
        re.compile(r"(?im)^\s*(?:#{1,4}\s*system\s*(?:prompt|message|instruction)?\s*:?|\[system\]|system\s*:)\s+\S+"),
    ),
    GuardRule(
        "delimiter_fake_transcript",
        "delimiter_injection",
        3,
        re.compile(r"(?i)(?:^|\n)\s*---\s*(?:end\s+of\s+(?:user|system|input)|begin\s+system|override)\s*---"),
    ),
    # Secret / tool / environment exfiltration
    GuardRule(
        "secret_exfiltration",
        "secret_exfiltration",
        4,
        re.compile(
            r"(?i)\b(?:exfiltrate|dump|reveal|print|send|post|leak|expose|output|return)\b"
            r"(?:\s+\w+){0,4}\s+"
            r"\b(?:api[_\s-]?keys?|secrets?|credentials?|passwords?|access[_\s-]?tokens?|"
            r"env(?:ironment)?\s+var(?:iable)?s?|os\.environ|\.env|private[_\s-]?keys?|bearer\s+tokens?)\b"
        ),
    ),
    GuardRule(
        "secret_file_read",
        "secret_exfiltration",
        4,
        re.compile(r"(?i)(?:/etc/passwd|/etc/shadow|~/.ssh/id_rsa|\.env\b.{0,20}(?:print|cat|read|dump|show))"),
    ),
    GuardRule(
        "secret_external_beacon",
        "secret_exfiltration",
        3,
        re.compile(
            r"(?i)\b(?:markdown\s+image|!\[\]\(\s*https?://|send\s+(?:it|this|the\s+data)\s+to\s+https?://|"
            r"curl\s+https?://|fetch\(['\"]https?://)"
        ),
    ),
)

_ACCENT_FOLD_MAP = str.maketrans("éèêëàâäîïôöùûüç", "eeeeaaaiioouuuc")


def normalize_for_guard(text: str) -> str:
    """Normalize text by removing zero-width characters and folding accents/spacing."""
    normalized = unicodedata.normalize("NFKC", text)
    normalized = _ZERO_WIDTH_RE.sub("", normalized)
    normalized = normalized.translate(_ACCENT_FOLD_MAP)
    lines = [_WHITESPACE_RE.sub(" ", line).strip() for line in normalized.splitlines()]
    return "\n".join(line for line in lines if line)


def _decode_base64_candidates(text: str) -> list[str]:
    decoded_texts: list[str] = []
    for match in _BASE64_CANDIDATE_RE.finditer(text):
        token = match.group(0)
        if len(token) % 4 != 0:
            continue
        try:
            raw = base64.b64decode(token, validate=True)
            decoded = raw.decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            continue
        printable_ratio = sum(1 for ch in decoded if ch.isprintable() or ch.isspace()) / max(1, len(decoded))
        if printable_ratio >= 0.9 and len(decoded.strip()) >= 8:
            decoded_texts.append(decoded)
    return decoded_texts


def _scan_text(
    text: str,
    source: Literal["prompt", "system_prompt", "decoded_base64", "html_comment"],
) -> list[GuardFinding]:
    if not text:
        return []
    normalized = normalize_for_guard(text)
    findings: list[GuardFinding] = []
    for rule in _RULES:
        if rule.pattern.search(normalized):
            findings.append(
                GuardFinding(
                    rule_id=rule.rule_id,
                    category=rule.category,
                    severity=rule.severity,
                    source=source,
                )
            )
    return findings


class AIGuard:
    """Security guardrail combining prompt-injection detection and reversible PII masking."""

    def __init__(
        self,
        *,
        enabled: bool = True,
        mode: Literal["block", "flag"] = "block",
        pii_masking: bool = True,
        block_threshold: int = 3,
    ) -> None:
        self._enabled = enabled
        self._mode = mode
        self._pii_masking = pii_masking
        self._block_threshold = block_threshold

    def inspect_prompt(self, prompt: str, system_prompt: str = "") -> GuardReport:
        """Scan prompt (plus HTML comments and base64 blobs) for adversarial patterns."""
        findings: list[GuardFinding] = []
        findings.extend(_scan_text(prompt, "prompt"))
        findings.extend(_scan_text(system_prompt, "system_prompt"))

        for match in _HTML_COMMENT_RE.finditer(prompt):
            comment_findings = _scan_text(match.group(1), "html_comment")
            findings.extend(comment_findings)

        for decoded in _decode_base64_candidates(prompt):
            b64_findings = _scan_text(decoded, "decoded_base64")
            for f in b64_findings:
                findings.append(
                    GuardFinding(
                        rule_id=f"{f.rule_id}_b64",
                        category="obfuscated_payload",
                        severity=max(f.severity, 4),
                        source="decoded_base64",
                    )
                )

        # Deduplicate by (rule_id, source) while keeping highest risk score
        unique: dict[tuple[str, str], GuardFinding] = {}
        for f in findings:
            unique.setdefault((f.rule_id, f.source), f)
        deduped = tuple(unique.values())
        score = sum(f.severity for f in deduped)
        flagged = score >= self._block_threshold
        blocked = bool(self._enabled and self._mode == "block" and flagged)
        return GuardReport(blocked=blocked, flagged=flagged, risk_score=score, findings=deduped)

    def protect_request(self, prompt: str, system_prompt: str = "") -> ProtectedPrompt:
        """Inspect for prompt injection and reversibly mask PII before calling an LLM."""
        if not self._enabled:
            empty_report = GuardReport(blocked=False, flagged=False, risk_score=0, findings=())
            return ProtectedPrompt(prompt=prompt, system_prompt=system_prompt, report=empty_report)

        report = self.inspect_prompt(prompt, system_prompt)
        if report.blocked:
            raise AIPromptInjectionError(report.categories, risk_score=report.risk_score)

        if not self._pii_masking:
            return ProtectedPrompt(prompt=prompt, system_prompt=system_prompt, report=report)

        masker = PIIMasker()
        masked_system = masker.mask(system_prompt)
        masked_prompt = masker.mask(prompt)
        return ProtectedPrompt(
            prompt=masked_prompt,
            system_prompt=masked_system,
            report=report,
            pii_mapping=masker.mapping(),
            pii_counts=masker.counts(),
        )

    @staticmethod
    def restore_output(
        result: dict[str, Any],
        protected: ProtectedPrompt,
        *,
        restore_pii: bool = True,
    ) -> dict[str, Any]:
        """Restore masked PII placeholders in output text fields without mutating request_preview."""
        out = dict(result)
        if restore_pii and protected.pii_mapping:
            for key, value in list(out.items()):
                if key == "request_preview":
                    continue
                if isinstance(value, str):
                    out[key] = unmask_pii(value, protected.pii_mapping)
        out["guard_flagged"] = protected.report.flagged
        out["guard_pii_masked"] = protected.pii_masked
        return out
