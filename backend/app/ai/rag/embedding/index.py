import logging
from collections.abc import Collection, Generator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from uuid import UUID

from app.ai.ports import AIError, Embedder, Vector, VectorStore
from app.ai.rag.chunking.chunks import Chunk
from app.errors import AppError

log = logging.getLogger(__name__)

# A first guess for text-embedding-3-small. Task 6.8 chooses it with the 40 test questions. Another
# model scores differently, so choose it again after a change.
CUT_OFF = 0.3


@dataclass(frozen=True)
class Closest:
    section_ids: list[UUID]  # Best first
    model: str  # The one that compared them: the main model or its backup


class PolicyIndex:
    """Finds sections by meaning, with any embedder and any vector store.

    With a backup, every chunk is embedded by both models beforehand. So when the main one stops,
    the question can be compared with vectors of the same model.

    It knows nothing about people. `PolicyService` says which policies may be searched, and never
    calls this with a database transaction open, because every method can be slow.
    """

    def __init__(
        self,
        embedder: Embedder,
        store: VectorStore,
        cut_off: float = CUT_OFF,
        backup: Embedder | None = None,
    ) -> None:
        self._main = embedder
        self._backup = backup
        self._embedders = [embedder, backup] if backup else [embedder]
        self._store = store
        self._cut_off = cut_off

    def add(self, chunks: Sequence[Chunk]) -> None:
        """Takes the place of everything stored for the same policies, so there are no copies."""
        with _as_app_error():
            self._replace(self._main, chunks)
        if self._backup:
            # A backup mustn't stop the work that it is there to protect.
            with _only_a_warning(self._backup):
                self._replace(self._backup, chunks)

    def sync(self, published: Mapping[UUID, Sequence[Chunk]], retired: Collection[UUID]) -> int:
        """Embeds only the policies that are new or changed, and clears retired ones.

        Returns how many chunks it embedded.
        """
        embedded = 0
        if self._backup:  # First, so it is ready even when the main model is down.
            with _only_a_warning(self._backup):
                embedded += self._sync(self._backup, published, retired)
        with _as_app_error():
            return embedded + self._sync(self._main, published, retired)

    def remove(self, policy_id: UUID) -> None:
        """Only tidies up. A search names the policies it may use, so leftovers are never found."""
        for embedder in self._embedders:
            self._remove(embedder, policy_id)

    def search(self, question: str, policy_ids: Sequence[UUID], limit: int) -> Closest:
        """The sections of these policies with the closest chunks, best first."""
        with _as_app_error():
            try:
                return self._closest(self._main, question, policy_ids, limit)
            except AIError:
                if not self._backup:
                    raise
                log.warning("Searching with the backup, %s", self._backup.name)
                return self._closest(self._backup, question, policy_ids, limit)

    # One model at a time. Each has its own space in the store.

    def _replace(self, embedder: Embedder, chunks: Sequence[Chunk]) -> None:
        vectors = embedder.embed([chunk.text for chunk in chunks])
        for policy_id in {chunk.policy_id for chunk in chunks}:
            self._store.remove(embedder.name, policy_id)
        self._store.put(
            embedder.name,
            [
                Vector(chunk.id, chunk.policy_id, values, chunk.metadata)
                for chunk, values in zip(chunks, vectors, strict=True)
            ],
        )

    def _sync(
        self,
        embedder: Embedder,
        published: Mapping[UUID, Sequence[Chunk]],
        retired: Collection[UUID],
    ) -> int:
        stored = self._store.contents(embedder.name)
        for policy_id in stored.keys() & set(retired):
            self._remove(embedder, policy_id)
        changed = [
            chunk
            for policy_id, chunks in published.items()
            if {chunk.id for chunk in chunks} != stored.get(policy_id, set())
            for chunk in chunks
        ]
        if changed:
            self._replace(embedder, changed)
        return len(changed)

    def _remove(self, embedder: Embedder, policy_id: UUID) -> None:
        try:
            self._store.remove(embedder.name, policy_id)
        except AIError:
            log.warning("The vectors of policy %s are still stored", policy_id)

    def _closest(
        self, embedder: Embedder, question: str, policy_ids: Sequence[UUID], limit: int
    ) -> Closest:
        [values] = embedder.embed([question])
        matches = self._store.search(embedder.name, values, policy_ids, limit)
        good = [match for match in matches if match.score >= self._cut_off]
        # A long section has several chunks. Its best one decides its place.
        sections = dict.fromkeys(UUID(str(match.metadata["section_id"])) for match in good)
        return Closest(list(sections), embedder.name)


@contextmanager
def _only_a_warning(backup: Embedder) -> Generator[None]:
    try:
        yield
    except AIError:
        log.warning("The backup, %s, misses policies. Run `make index` later", backup.name)


@contextmanager
def _as_app_error() -> Generator[None]:
    try:
        yield
    except AIError:
        message = "Policy search isn't working right now. Please try again in a few minutes."
        raise AppError(503, "search_unavailable", message) from None
