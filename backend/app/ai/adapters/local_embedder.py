import logging
from collections.abc import Callable, Sequence

from app.ai.ports import AIError

log = logging.getLogger(__name__)

Embed = Callable[[list[str]], Sequence[Sequence[float]]]


class LocalEmbedder:
    """A small model that runs on this computer. It needs no key and no credit."""

    def __init__(self, name: str, load: Callable[[], Embed]) -> None:
        # Loads when first used, so the app starts quickly.
        self.name = name
        self._load = load
        self._embed: Embed | None = None

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        try:
            self._embed = self._embed or self._load()
            return [[float(value) for value in vector] for vector in self._embed(list(texts))]
        # The library promises no error types, and downloads the model the first time.
        except Exception as error:
            message = f"{self.name} failed: {type(error).__name__}"
            log.warning(message)
            raise AIError(message) from None


def local_embedder(name: str) -> LocalEmbedder:
    """Chroma brings this model along. The first use downloads about 80 MB."""

    def load() -> Embed:
        from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

        return ONNXMiniLM_L6_V2()

    return LocalEmbedder(name, load)
