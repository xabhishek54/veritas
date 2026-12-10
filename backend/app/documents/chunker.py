"""Deterministic document chunking with stable passage IDs and SHA-256 hashes."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass


def sha256_text(text: str) -> str:
    """Compute SHA-256 hex digest for UTF-8 text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ChunkedPassage:
    passage_id: str
    source_id: str
    passage_index: int
    text: str
    content_hash: str
    page_number: int | None = None
    row_reference: str | None = None
    heading: str | None = None


_HEADING_RE = re.compile(r"^#{1,6}\s+(.+)$")


def chunk_document(
    source_id: str,
    raw_text: str,
    *,
    max_chars: int = 800,
    page_number: int | None = None,
    row_reference: str | None = None,
) -> list[ChunkedPassage]:
    """Split raw document text into stable, hash-verified passages (<source_id>-P0001)."""
    normalized = raw_text.replace("\r\n", "\n").strip()
    if not normalized:
        return []

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", normalized) if p.strip()]
    passages: list[ChunkedPassage] = []
    current_heading: str | None = None
    buffer: list[str] = []
    buffer_len = 0

    def _flush() -> None:
        nonlocal buffer, buffer_len
        if not buffer:
            return
        combined = "\n\n".join(buffer)
        idx = len(passages) + 1
        passages.append(
            ChunkedPassage(
                passage_id=f"{source_id}-P{idx:04d}",
                source_id=source_id,
                passage_index=idx,
                text=combined,
                content_hash=sha256_text(combined),
                page_number=page_number,
                row_reference=row_reference,
                heading=current_heading,
            )
        )
        buffer = []
        buffer_len = 0

    for para in paragraphs:
        heading_match = _HEADING_RE.match(para)
        if heading_match and "\n" not in para:
            _flush()
            current_heading = heading_match.group(1).strip()
            continue

        if len(para) > max_chars:
            _flush()
            # Split oversized single paragraph along sentence or character boundaries.
            start = 0
            while start < len(para):
                piece = para[start : start + max_chars].strip()
                if piece:
                    idx = len(passages) + 1
                    passages.append(
                        ChunkedPassage(
                            passage_id=f"{source_id}-P{idx:04d}",
                            source_id=source_id,
                            passage_index=idx,
                            text=piece,
                            content_hash=sha256_text(piece),
                            page_number=page_number,
                            row_reference=row_reference,
                            heading=current_heading,
                        )
                    )
                start += max_chars
            continue

        projected = buffer_len + len(para) + (2 if buffer else 0)
        if projected > max_chars and buffer:
            _flush()

        buffer.append(para)
        buffer_len += len(para) + (2 if len(buffer) > 1 else 0)

    _flush()
    return passages
