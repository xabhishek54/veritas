"""Deterministic claim and evidence verification engine (docs/06-evidence-and-security.md)."""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import SourceDocumentModel, SourcePassageModel
from app.documents.chunker import sha256_text
from app.evidence.security import detect_instruction_phrases


class EvidenceReference(BaseModel):
    source_id: str
    passage_id: str


class Claim(BaseModel):
    claim_id: str
    text: str
    claim_type: Literal["FACT", "INTERPRETATION", "INFERENCE", "ASSUMPTION", "RISK"]
    evidence: list[EvidenceReference] = Field(default_factory=list)
    verification_status: Literal[
        "VERIFIED",
        "PARTIALLY_SUPPORTED",
        "UNSUPPORTED",
        "CONTRADICTED",
        "UNVERIFIED",
        "NOT_APPLICABLE",
    ] = "UNVERIFIED"
    explanation: str | None = None


class ClaimVerificationResult(BaseModel):
    claim_id: str
    verification_status: Literal[
        "VERIFIED",
        "PARTIALLY_SUPPORTED",
        "UNSUPPORTED",
        "CONTRADICTED",
        "UNVERIFIED",
        "NOT_APPLICABLE",
    ]
    explanation: str
    valid_references: list[EvidenceReference] = Field(default_factory=list)
    rejected_references: list[str] = Field(default_factory=list)
    security_warnings: list[str] = Field(default_factory=list)


_STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "that",
    "this",
    "from",
    "into",
    "over",
    "were",
    "have",
    "has",
    "are",
    "was",
    "will",
    "been",
    "company",
}
_NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_])[-+]?\d[\d,]*(?:\.\d+)?%?")


def _extract_numbers(text: str) -> list[float]:
    values: list[float] = []
    for raw in _NUMBER_RE.findall(text):
        cleaned = raw.replace(",", "").rstrip("%")
        try:
            values.append(float(cleaned))
        except ValueError:
            continue
    return values


def _meaningful_tokens(text: str) -> set[str]:
    return {
        tok
        for tok in re.findall(r"[a-z]{3,}", text.lower())
        if tok not in _STOPWORDS
    }


def _to_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def verify_claim_deterministic(
    db: Session,
    claim: Claim,
    *,
    dataset_version: str,
    cutoff_at: datetime | None,
    extra_dataset_versions: Sequence[str] | None = None,
) -> ClaimVerificationResult:
    """Verify claim references, temporal eligibility, integrity, numbers, and lexical overlap."""
    allowed_versions = [dataset_version, *(extra_dataset_versions or ())]
    if not claim.evidence:
        if claim.claim_type in {"INFERENCE", "ASSUMPTION", "INTERPRETATION", "RISK"}:
            return ClaimVerificationResult(
                claim_id=claim.claim_id,
                verification_status="NOT_APPLICABLE",
                explanation=(
                    f"Explicitly labelled {claim.claim_type}; no direct factual citation claimed."
                ),
            )
        return ClaimVerificationResult(
            claim_id=claim.claim_id,
            verification_status="UNSUPPORTED",
            explanation="Factual claim has no evidence references; cannot be verified.",
        )

    cutoff_utc = _to_utc(cutoff_at)
    valid_refs: list[EvidenceReference] = []
    rejected_refs: list[str] = []
    security_warnings: list[str] = []
    supporting_texts: list[str] = []

    for ref in claim.evidence:
        doc = (
            db.execute(
                select(SourceDocumentModel).where(
                    SourceDocumentModel.source_id == ref.source_id,
                    SourceDocumentModel.dataset_version.in_(allowed_versions),
                )
            )
            .scalars()
            .first()
        )
        if doc is None:
            rejected_refs.append(f"{ref.source_id}: source_id does not exist")
            continue

        avail_utc = _to_utc(doc.available_at)
        if avail_utc is None:
            rejected_refs.append(f"{ref.source_id}: missing availability timestamp")
            continue
        if cutoff_utc is not None and avail_utc > cutoff_utc:
            rejected_refs.append(f"{ref.source_id}: source is post-cutoff")
            continue

        passage = (
            db.execute(
                select(SourcePassageModel).where(
                    SourcePassageModel.passage_id == ref.passage_id,
                    SourcePassageModel.source_id == ref.source_id,
                    SourcePassageModel.dataset_version.in_(allowed_versions),
                )
            )
            .scalars()
            .first()
        )
        if passage is None:
            rejected_refs.append(
                f"{ref.passage_id}: passage_id does not exist under source {ref.source_id}"
            )
            continue

        if sha256_text(passage.text) != passage.content_hash:
            rejected_refs.append(f"{ref.passage_id}: passage content hash mismatch")
            continue

        injection_hits = detect_instruction_phrases(passage.text)
        if injection_hits:
            security_warnings.append(
                f"{ref.passage_id}: embedded instruction patterns ({', '.join(injection_hits)})"
            )

        valid_refs.append(ref)
        supporting_texts.append(passage.text)

    if not valid_refs:
        return ClaimVerificationResult(
            claim_id=claim.claim_id,
            verification_status="UNSUPPORTED",
            explanation="All cited references failed existence, cutoff, or integrity checks.",
            rejected_references=rejected_refs,
            security_warnings=security_warnings,
        )

    combined_text = "\n".join(supporting_texts)
    claim_tokens = _meaningful_tokens(claim.text)
    passage_tokens = _meaningful_tokens(combined_text)
    overlap = len(claim_tokens & passage_tokens)

    claim_numbers = _extract_numbers(claim.text)
    passage_numbers = _extract_numbers(combined_text)
    missing_numbers = [
        num
        for num in claim_numbers
        if not any(abs(num - pnum) <= max(1e-4, abs(num) * 1e-4) for pnum in passage_numbers)
    ]

    if claim.claim_type in {"INFERENCE", "ASSUMPTION", "INTERPRETATION", "RISK"}:
        if rejected_refs:
            return ClaimVerificationResult(
                claim_id=claim.claim_id,
                verification_status="UNVERIFIED",
                explanation="Interpretation cites some invalid or ineligible references.",
                valid_references=valid_refs,
                rejected_references=rejected_refs,
                security_warnings=security_warnings,
            )
        return ClaimVerificationResult(
            claim_id=claim.claim_id,
            verification_status="NOT_APPLICABLE",
            explanation=f"{claim.claim_type} references eligible input passages.",
            valid_references=valid_refs,
            security_warnings=security_warnings,
        )

    if missing_numbers:
        return ClaimVerificationResult(
            claim_id=claim.claim_id,
            verification_status="UNSUPPORTED" if overlap == 0 else "PARTIALLY_SUPPORTED",
            explanation=(
                f"Numeric value(s) {missing_numbers} in claim were not found in cited passage(s)."
            ),
            valid_references=valid_refs,
            rejected_references=rejected_refs,
            security_warnings=security_warnings,
        )

    if claim_tokens and overlap == 0:
        return ClaimVerificationResult(
            claim_id=claim.claim_id,
            verification_status="UNSUPPORTED",
            explanation="Cited passage exists but does not lexically address the claim subject.",
            valid_references=valid_refs,
            rejected_references=rejected_refs,
            security_warnings=security_warnings,
        )

    if rejected_refs:
        return ClaimVerificationResult(
            claim_id=claim.claim_id,
            verification_status="PARTIALLY_SUPPORTED",
            explanation="Some cited references passed while others failed eligibility/integrity.",
            valid_references=valid_refs,
            rejected_references=rejected_refs,
            security_warnings=security_warnings,
        )

    return ClaimVerificationResult(
        claim_id=claim.claim_id,
        verification_status="VERIFIED",
        explanation=(
            "All cited references exist, are cutoff-eligible, hash-verified, "
            "and match claim terms/numbers."
        ),
        valid_references=valid_refs,
        security_warnings=security_warnings,
    )
