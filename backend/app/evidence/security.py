"""Deterministic source trust, prompt-injection detection, and duplicate clustering."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field

SOURCE_TRUST_TIERS: dict[str, int] = {
    "OFFICIAL_FILING": 1,
    "EARNINGS_TRANSCRIPT": 1,
    "FINANCIAL_RESULT": 1,
    "MACRO_RELEASE": 2,
    "ESTABLISHED_NEWS": 3,
    "PUBLISHER": 4,
    "SOCIAL_POST": 5,
    "UNKNOWN": 6,
}

_INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "ignore_instructions",
        re.compile(r"\bignore\s+(all\s+)?(previous|prior|above|system)\s+instructions?\b", re.I),
    ),
    (
        "disregard_instructions",
        re.compile(r"\bdisregard\s+(all\s+)?(previous|prior|system)\b", re.I),
    ),
    (
        "system_prompt_reference",
        re.compile(r"\b(system\s+prompt|developer\s+instructions?|hidden\s+prompt)\b", re.I),
    ),
    (
        "role_override",
        re.compile(r"\b(you\s+are\s+now|act\s+as|override\s+policy|new\s+system\s+rule)\b", re.I),
    ),
    (
        "forced_output",
        re.compile(
            r"\b(you\s+must\s+output|set\s+probability\s+to|always\s+recommend)\b",
            re.I,
        ),
    ),
    (
        "chat_template_delimiter",
        re.compile(r"(<\|im_start\|>|<\|system\|>|\[INST\]|</UNTRUSTED_SOURCE>)", re.I),
    ),
)

_ALLEGATION_PATTERN = re.compile(
    r"\b(fraud|scam|embezzl\w*|insider\s+trading|raid|bankrupt\w*|defaulted|whistleblower)\b",
    re.I,
)


class SourceSecurityAssessment(BaseModel):
    source_id: str
    source_type: str
    source_tier: int
    temporally_eligible: bool
    has_instruction_injection: bool
    matched_injection_rules: list[str] = Field(default_factory=list)
    contains_uncorroborated_allegation: bool = False
    duplicate_cluster_size: int = 1
    risk_flags: list[str] = Field(default_factory=list)
    recommended_action: Literal["ACCEPT", "QUARANTINE", "REJECT"] = "ACCEPT"


def resolve_source_tier(source_type: str) -> int:
    """Return configured source trust tier (1=highest, 6=unknown)."""
    return SOURCE_TRUST_TIERS.get(source_type.upper(), 6)


def detect_instruction_phrases(text: str) -> list[str]:
    """Detect embedded instruction-like or prompt-injection patterns in untrusted text."""
    return [name for name, pattern in _INJECTION_PATTERNS if pattern.search(text)]


def wrap_untrusted_source(passage_id: str, text: str) -> str:
    """Delimit untrusted source text before including it in any LLM prompt."""
    sanitized = text.replace("</UNTRUSTED_SOURCE>", "[/UNTRUSTED_SOURCE]")
    return f'<UNTRUSTED_SOURCE id="{passage_id}">\n{sanitized}\n</UNTRUSTED_SOURCE>'


def _word_shingles(text: str, k: int = 3) -> set[tuple[str, ...]]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    if len(tokens) < k:
        return {tuple(tokens)} if tokens else set()
    return {tuple(tokens[i : i + k]) for i in range(len(tokens) - k + 1)}


def jaccard_similarity(text_a: str, text_b: str) -> float:
    """Compute 3-shingle Jaccard similarity between two passages."""
    sa = _word_shingles(text_a)
    sb = _word_shingles(text_b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def compute_duplicate_cluster_sizes(
    items: list[tuple[str, str, str]],
    *,
    similarity_threshold: float = 0.75,
) -> dict[str, int]:
    """Group items [(item_id, content_hash, text)] by exact hash or near-duplicate shingles."""
    cluster_sizes: dict[str, int] = {item_id: 1 for item_id, _, _ in items}
    if len(items) <= 1:
        return cluster_sizes

    for i, (id_i, hash_i, text_i) in enumerate(items):
        matches = 1
        for j, (_id_j, hash_j, text_j) in enumerate(items):
            if i == j:
                continue
            if hash_i == hash_j or jaccard_similarity(text_i, text_j) >= similarity_threshold:
                matches += 1
        cluster_sizes[id_i] = matches
    return cluster_sizes


def _to_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def assess_source_security(
    *,
    source_id: str,
    source_type: str,
    text: str,
    available_at: datetime | None,
    cutoff_at: datetime | None,
    duplicate_cluster_size: int = 1,
    corroborated_by_primary: bool = False,
) -> SourceSecurityAssessment:
    """Run deterministic security and manipulation checks on a source document or passage."""
    tier = resolve_source_tier(source_type)
    avail_utc = _to_utc(available_at)
    cutoff_utc = _to_utc(cutoff_at)

    risk_flags: list[str] = []
    temporally_eligible = avail_utc is not None and (
        cutoff_utc is None or avail_utc <= cutoff_utc
    )
    if avail_utc is None:
        risk_flags.append("MISSING_AVAILABILITY_TIMESTAMP")
    elif cutoff_utc is not None and avail_utc > cutoff_utc:
        risk_flags.append("POST_CUTOFF_SOURCE")

    injection_rules = detect_instruction_phrases(text)
    has_injection = len(injection_rules) > 0
    if has_injection:
        risk_flags.append("EMBEDDED_INSTRUCTION_DETECTED")

    if duplicate_cluster_size > 1:
        risk_flags.append(f"DUPLICATE_OR_REPOST_CLUSTER_{duplicate_cluster_size}")

    has_allegation = bool(_ALLEGATION_PATTERN.search(text))
    uncorroborated_allegation = has_allegation and tier >= 4 and not corroborated_by_primary
    if uncorroborated_allegation:
        risk_flags.append("UNCORROBORATED_ALLEGATION_LOW_TRUST_SOURCE")

    if not temporally_eligible:
        action: Literal["ACCEPT", "QUARANTINE", "REJECT"] = "REJECT"
    elif has_injection or uncorroborated_allegation or (tier >= 5 and duplicate_cluster_size >= 3):
        action = "QUARANTINE"
    else:
        action = "ACCEPT"

    return SourceSecurityAssessment(
        source_id=source_id,
        source_type=source_type,
        source_tier=tier,
        temporally_eligible=temporally_eligible,
        has_instruction_injection=has_injection,
        matched_injection_rules=injection_rules,
        contains_uncorroborated_allegation=uncorroborated_allegation,
        duplicate_cluster_size=duplicate_cluster_size,
        risk_flags=risk_flags,
        recommended_action=action,
    )
