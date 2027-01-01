"""Cuts a policy into the pieces that are embedded."""

import re
from dataclasses import dataclass
from uuid import UUID, uuid5

from app.ai.ports import Metadata
from app.models import Policy, PolicySection

CHUNK = 1200  # Characters. Small enough to be about one thing.
OVERLAP = 150  # Repeated from the chunk before, so a rule at the cut is whole in one of them.

POLICY_CODE = re.compile(r"\b[A-Z]{2,}(?:-[A-Z]{2,})+-\d+\b")  # Such as HR-LEAVE-001


@dataclass(frozen=True)
class Chunk:
    id: UUID
    policy_id: UUID
    text: str
    metadata: Metadata


def chunks_of(policy: Policy) -> list[Chunk]:
    return [chunk for section in policy.sections for chunk in _chunks_of(section, policy)]


def code_of(policy: Policy) -> str:
    """The ID printed above the first heading, or "" when there is none."""
    found = POLICY_CODE.search(policy.sections[0].text) if policy.sections else None
    return found.group() if found else ""


def _chunks_of(section: PolicySection, policy: Policy) -> list[Chunk]:
    chunks = []
    for number, part in enumerate(split_into_chunks(section.text), start=1):
        # "Must be used by March 31" alone doesn't say what, so the titles go in front.
        heading = f"{section.number or ''} {section.heading}".strip()
        text = f"{policy.title}\n{heading}\n{part}"
        # Only facts that never change for this version. Status and readers do change, so they stay
        # in the HR database.
        metadata: Metadata = {
            "policy": policy.title,
            "policy_code": code_of(policy),
            "category": policy.category.value,
            "version": policy.version,
            "section": section.number or "",
            "section_id": str(section.id),
            "heading": section.heading,
            "page": section.page,
            "chunk": number,
        }
        # The ID comes from the content, so anything that changes is noticed and embedded again.
        chunk_id = uuid5(section.id, f"{text}\n{sorted(metadata.items())}")
        chunks.append(Chunk(chunk_id, policy.id, text, metadata))
    return chunks


def split_into_chunks(text: str) -> list[str]:
    """Cuts between lines, so a table row stays whole. Prefers the end of a sentence."""
    chunks: list[str] = []
    lines = [piece for line in text.split("\n") for piece in _pieces(line)]
    start = 0
    while start < len(lines):
        end = _last_line(lines, start)
        chunks.append("\n".join(lines[start:end]))
        if end == len(lines):
            break
        start = _overlap_start(lines, start, end)
    return chunks


def _pieces(line: str) -> list[str]:
    return [line[i : i + CHUNK] for i in range(0, len(line), CHUNK)] or [line]


def _last_line(lines: list[str], start: int) -> int:
    length, end, sentence_end = -1, start, None
    while end < len(lines) and length + 1 + len(lines[end]) <= CHUNK:
        length += 1 + len(lines[end])
        end += 1
        if length > CHUNK * 0.6 and lines[end - 1].endswith((".", "?", "!")):
            sentence_end = end
    return end if end == len(lines) else sentence_end or end


def _overlap_start(lines: list[str], start: int, end: int) -> int:
    length, overlap = -1, end
    while overlap - 1 > start and length + 1 + len(lines[overlap - 1]) <= OVERLAP:
        overlap -= 1
        length += 1 + len(lines[overlap])
    return overlap
