import logging
import re
from collections.abc import Callable, Generator, Sequence
from contextlib import contextmanager
from functools import partial
from urllib.parse import urlsplit
from uuid import UUID

import chromadb
import httpx
from chromadb.api import ClientAPI
from chromadb.config import Settings as ChromaSettings
from chromadb.errors import ChromaError

from app.ai.ports import AIError, Match, Vector

log = logging.getLogger(__name__)

GROUP = "group"


class ChromaVectorStore:
    """Keeps vectors in Chroma, one collection for each space.

    Text, status and readers never go in. They stay in the HR database, so there is one truth about
    who may read what.
    """

    def __init__(self, connect: Callable[[], ClientAPI]) -> None:
        # Connects when first used, so the rest of the app starts without Chroma.
        self._connect = connect
        self._client: ClientAPI | None = None

    def put(self, space: str, vectors: Sequence[Vector]) -> None:
        if not vectors:
            return
        with self._collection(space) as collection:
            collection.upsert(
                ids=[str(v.id) for v in vectors],
                embeddings=[v.values for v in vectors],
                metadatas=[{**v.metadata, GROUP: str(v.group)} for v in vectors],
            )

    def remove(self, space: str, group: UUID) -> None:
        with self._collection(space) as collection:
            collection.delete(where={GROUP: str(group)})

    def contents(self, space: str) -> dict[UUID, set[UUID]]:
        with self._collection(space) as collection:
            stored = collection.get(include=["metadatas"])
        found: dict[UUID, set[UUID]] = {}
        for i, metadata in zip(stored["ids"], stored["metadatas"] or [], strict=True):
            found.setdefault(UUID(str(metadata[GROUP])), set()).add(UUID(i))
        return found

    def search(
        self, space: str, values: list[float], groups: Sequence[UUID], limit: int
    ) -> list[Match]:
        if not groups:
            return []
        with self._collection(space) as collection:
            found = collection.query(
                query_embeddings=[values],
                n_results=limit,
                where={GROUP: {"$in": [str(group) for group in groups]}},
                include=["distances", "metadatas"],
            )
        distances = (found["distances"] or [[]])[0]
        metadatas = (found["metadatas"] or [[]])[0]
        # Chroma gives the cosine distance, where 0 is the same direction.
        return [
            Match(UUID(i), round(1 - distance, 3), {k: v for k, v in facts.items() if k != GROUP})
            for i, distance, facts in zip(found["ids"][0], distances, metadatas, strict=True)
        ]

    @contextmanager
    def _collection(self, space: str) -> Generator[chromadb.Collection]:
        try:
            self._client = self._client or self._connect()
            yield self._client.get_or_create_collection(
                re.sub(r"[^a-zA-Z0-9._-]", "-", f"policies-{space}"),
                configuration={"hnsw": {"space": "cosine"}},
                embedding_function=None,  # Our own embedder makes the vectors.
            )
        # A server that isn't running is a ValueError when connecting.
        except (ChromaError, httpx.HTTPError, ValueError) as error:
            message = f"Chroma failed: {type(error).__name__}"
            log.warning(message)
            raise AIError(message) from None


def temporary_chroma() -> ChromaVectorStore:
    """In memory, and gone when the program ends."""
    return ChromaVectorStore(
        partial(chromadb.EphemeralClient, settings=ChromaSettings(anonymized_telemetry=False))
    )


def chroma_at(url: str) -> ChromaVectorStore:
    """Uses a Chroma server, because two programs can't safely share one Chroma folder."""
    address = urlsplit(url)
    return ChromaVectorStore(
        partial(
            chromadb.HttpClient,
            host=address.hostname or "localhost",
            port=address.port or (443 if address.scheme == "https" else 80),
            ssl=address.scheme == "https",
            settings=ChromaSettings(anonymized_telemetry=False),
        )
    )
