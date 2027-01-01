"""What the app needs from AI services, in its own words. Adapters in this folder provide it.

Code outside this folder uses only these names, so a new provider or vector database means a new
adapter and one changed line in `setup.py`.
"""

from collections.abc import Generator, Mapping, Sequence
from dataclasses import dataclass
from typing import Literal, Protocol
from uuid import UUID

from pydantic import BaseModel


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


class FormModel(Protocol):
    """A language model that answers by filling in a form, so code can use the answer."""

    name: str

    def fill_in[T: BaseModel](self, instructions: str, text: str, form: type[T]) -> T:
        """Raises AIError when the answer doesn't fit the form."""
        ...


@dataclass(frozen=True)
class Message:
    role: Literal["system", "user", "assistant"]
    text: str


class ChatModel(Protocol):
    """A language model that answers a conversation with text."""

    name: str

    def write(self, messages: Sequence[Message]) -> Generator[str]:
        """Yields the answer in pieces, as the model writes it. Raises AIError, also halfway."""
        ...


class LanguageModel(ChatModel, FormModel, Protocol):
    """One that can do both."""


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
