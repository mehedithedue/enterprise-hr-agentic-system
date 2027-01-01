"""What the app needs from AI services, in its own words. Adapters in this folder provide it.

Code outside this folder uses only these names, so a new provider or vector database means a new
adapter and one changed line in `setup.py`.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


class AIError(Exception):
    """An AI service didn't do its work. Holds no details that came from outside."""


Metadata = Mapping[str, str | int]  # Facts about what a vector stands for


@dataclass(frozen=True)
class Vector:
    id: UUID
    group: UUID  # What it belongs to. Searches and removals name groups.
    values: list[float]
    metadata: Metadata


@dataclass(frozen=True)
class Match:
    id: UUID
    score: float  # Cosine similarity. 1 is the same direction.
    metadata: Metadata


class Embedder(Protocol):
    name: str  # The provider and model. Vectors from different models can't be compared.

    def embed(self, texts: Sequence[str]) -> list[list[float]]: ...


class VectorStore(Protocol):
    """Each `space` holds the vectors of one model."""

    def put(self, space: str, vectors: Sequence[Vector]) -> None:
        """Adds them, or replaces the ones with the same ID."""
        ...

    def remove(self, space: str, group: UUID) -> None: ...

    def contents(self, space: str) -> dict[UUID, set[UUID]]:
        """The IDs in each group."""
        ...

    def search(
        self, space: str, values: list[float], groups: Sequence[UUID], limit: int
    ) -> list[Match]:
        """The closest ones, best first. Looks only inside these groups."""
        ...
