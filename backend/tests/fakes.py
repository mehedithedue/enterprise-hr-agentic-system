from collections.abc import Sequence
from math import hypot, sumprod
from uuid import UUID
from zlib import crc32

from pydantic import BaseModel

from app.ai.ports import AIError, Match, Vector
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
