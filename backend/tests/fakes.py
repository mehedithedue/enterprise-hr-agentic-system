from collections.abc import Generator, Sequence
from math import hypot, sumprod
from typing import Literal
from uuid import UUID
from zlib import crc32

from pydantic import BaseModel

from app.ai.agent.engine import Part
from app.ai.ports import AIError, Match, Message, Vector
from app.ai.rag.retrieval.hybrid_search import words_of

SAME_MEANING = {"holiday": "vacation", "leftover": "unused"}


class FakeEmbedder:
    """Stands in for the real model: texts that share words, or known synonyms, are close."""

    def __init__(self, name: str = "fake:model") -> None:
        self.name = name
        self.asked: list[str] = []
        self.broken = False

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        if self.broken:
            raise AIError("The fake is broken")
        self.asked += texts
        return [self._vector(text) for text in texts]

    def _vector(self, text: str) -> list[float]:
        vector = [0.0] * 4096
        for word in words_of(text):
            vector[crc32(SAME_MEANING.get(word, word).encode()) % len(vector)] = 1.0
        return vector


class FakeModel:
    """Stands in for a model that fills in a form. It always gives the same answer."""

    name = "fake:judge"

    def __init__(self, answer: BaseModel, fails_on: str | None = None) -> None:
        self._answer = answer
        self._fails_on = fails_on
        self.asked: list[tuple[str, str]] = []

    def fill_in[T: BaseModel](self, instructions: str, text: str, form: type[T]) -> T:
        self.asked.append((instructions, text))
        if self._fails_on and self._fails_on in text:
            raise AIError("The fake is broken")
        return form.model_validate(self._answer.model_dump())


class FakeLanguageModel:
    """Writes the same pieces each time, and fills in the same form."""

    def __init__(
        self, name: str = "fake:model", *pieces: str, form: BaseModel | None = None
    ) -> None:
        self.name = name
        self._pieces = pieces
        self._form = form
        self.asked_to_write: list[Sequence[Message]] = []
        self.asked_to_fill_in: list[tuple[str, str]] = []
        self.broken = False
        self.breaks_after: int | None = None  # How many pieces still arrive
        self.closed = False

    def write(self, messages: Sequence[Message]) -> Generator[str]:
        self.asked_to_write.append(messages)
        try:
            if self.broken:
                raise AIError("The fake is broken")
            for count, piece in enumerate(self._pieces):
                if count == self.breaks_after:
                    raise AIError("The fake is broken")
                yield piece
        finally:
            self.closed = True

    def fill_in[T: BaseModel](self, instructions: str, text: str, form: type[T]) -> T:
        self.asked_to_fill_in.append((instructions, text))
        if self.broken or self._form is None:
            raise AIError("The fake is broken")
        return form.model_validate(self._form.model_dump())


class FakeEngine:
    """Stands in for the assistant. It plays the parts it was given. An exception is raised."""

    def __init__(self, *parts: Part | Exception) -> None:
        self.parts = parts
        self.asked: list[tuple[UUID | str, ...]] = []
        self.played = 0
        self.ended = False

    def run(self, chat_id: UUID, text: str) -> Generator[Part]:
        self.asked.append((chat_id, text))
        return self._play()

    def resume(
        self, chat_id: UUID, action_id: UUID, answer: Literal["confirm", "cancel"]
    ) -> Generator[Part]:
        self.asked.append((chat_id, action_id, answer))
        return self._play()

    def _play(self) -> Generator[Part]:
        try:
            for part in self.parts:
                if isinstance(part, Exception):
                    raise part
                self.played += 1
                yield part
        finally:
            self.ended = True


class FakeVectorStore:
    """Stands in for Chroma. tests/ai/test_vector_stores.py checks that both behave the same."""

    def __init__(self) -> None:
        self.spaces: dict[str, dict[UUID, Vector]] = {}
        self.broken = False

    def _space(self, space: str) -> dict[UUID, Vector]:
        if self.broken:
            raise AIError("The fake is broken")
        return self.spaces.setdefault(space, {})

    def put(self, space: str, vectors: Sequence[Vector]) -> None:
        self._space(space).update({vector.id: vector for vector in vectors})

    def remove(self, space: str, group: UUID) -> None:
        kept = {i: v for i, v in self._space(space).items() if v.group != group}
        self.spaces[space] = kept

    def contents(self, space: str) -> dict[UUID, set[UUID]]:
        found: dict[UUID, set[UUID]] = {}
        for vector in self._space(space).values():
            found.setdefault(vector.group, set()).add(vector.id)
        return found

    def search(
        self, space: str, values: list[float], groups: Sequence[UUID], limit: int
    ) -> list[Match]:
        matches = [
            Match(v.id, round(cosine(values, v.values), 3), v.metadata)
            for v in self._space(space).values()
            if v.group in groups
        ]
        return sorted(matches, key=lambda match: match.score, reverse=True)[:limit]


def cosine(a: list[float], b: list[float]) -> float:
    lengths = hypot(*a) * hypot(*b)
    return sumprod(a, b) / lengths if lengths else 0
