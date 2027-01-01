import logging
from collections.abc import Collection, Generator, Mapping, Sequence
from contextlib import contextmanager
from uuid import UUID

from app.ai.ports import AIError, Embedder, Vector, VectorStore
from app.ai.rag.chunking.chunks import Chunk
from app.errors import AppError

log = logging.getLogger(__name__)

# A first guess for text-embedding-3-small. Task 6.8 chooses it with the 40 test questions. Another
# model scores differently, so choose it again after a change.
CUT_OFF = 0.3


class PolicyIndex:
    """Finds sections by meaning, with any embedder and any vector store.

    It knows nothing about people. `PolicyService` says which policies may be searched, and never
    calls this with a database transaction open, because every method can be slow.
    """

    def __init__(self, embedder: Embedder, store: VectorStore, cut_off: float = CUT_OFF) -> None:
        self._embedder = embedder
        self._store = store
        self._cut_off = cut_off

    def add(self, chunks: Sequence[Chunk]) -> None:
        """Takes the place of everything stored for the same policies, so there are no copies."""
        with _as_app_error():
            vectors = self._embedder.embed([chunk.text for chunk in chunks])
            for policy_id in {chunk.policy_id for chunk in chunks}:
                self._store.remove(self._embedder.name, policy_id)
            self._store.put(
                self._embedder.name,
                [
                    Vector(chunk.id, chunk.policy_id, values, chunk.metadata)
                    for chunk, values in zip(chunks, vectors, strict=True)
                ],
            )

    def sync(self, published: Mapping[UUID, Sequence[Chunk]], retired: Collection[UUID]) -> int:
        """Embeds only the policies that are new or changed, and clears retired ones.

        Returns how many chunks it embedded.
        """
        with _as_app_error():
            stored = self._store.contents(self._embedder.name)
        for policy_id in stored.keys() & set(retired):
            self.remove(policy_id)
        changed = [
            chunk
            for policy_id, chunks in published.items()
            if {chunk.id for chunk in chunks} != stored.get(policy_id, set())
            for chunk in chunks
        ]
        if changed:
            self.add(changed)
        return len(changed)

    def remove(self, policy_id: UUID) -> None:
        """Only tidies up. A search names the policies it may use, so leftovers are never found."""
        try:
            self._store.remove(self._embedder.name, policy_id)
        except AIError:
            log.warning("The vectors of policy %s are still stored", policy_id)

    def search(self, question: str, policy_ids: Sequence[UUID], limit: int) -> list[UUID]:
        """The sections of these policies with the closest chunks, best first."""
        with _as_app_error():
            [values] = self._embedder.embed([question])
            matches = self._store.search(self._embedder.name, values, policy_ids, limit)
        good = [match for match in matches if match.score >= self._cut_off]
        # A long section has several chunks. Its best one decides its place.
        return list(dict.fromkeys(UUID(str(match.metadata["section_id"])) for match in good))


@contextmanager
def _as_app_error() -> Generator[None]:
    try:
        yield
    except AIError:
        message = "Policy search isn't working right now. Please try again in a few minutes."
        raise AppError(503, "search_unavailable", message) from None
