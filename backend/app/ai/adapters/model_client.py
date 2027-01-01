"""The one place that sends requests to a company that runs models."""

import logging
from collections.abc import Generator, Sequence
from contextlib import contextmanager
from itertools import batched

# This library is only the client. Every provider in PROVIDERS accepts its requests, so a provider
# is an address, a key and a model name.
from openai import OpenAI as ApiClient
from openai import OpenAIError as ApiError
from pydantic import BaseModel, ValidationError

from app.ai.ports import AIError
from app.settings import PROVIDERS, Settings, split_model

log = logging.getLogger(__name__)

# Providers limit how much fits in one request. 100 full sections stay below the limits we know.
BATCH = 100


class ModelClient:
    """One model at one provider."""

    def __init__(self, client: ApiClient, name: str) -> None:
        self.name = name
        self._client = client
        self._model = split_model(name)[1]

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for batch in batched(texts, BATCH, strict=False):
            with self._errors_translated():
                reply = self._client.embeddings.create(model=self._model, input=list(batch))
            if len(reply.data) != len(batch):
                raise AIError(f"{self.name} left out a vector")
            vectors += [e.embedding for e in sorted(reply.data, key=lambda e: e.index)]
        return vectors

    def fill_in[T: BaseModel](self, instructions: str, text: str, form: type[T]) -> T:
        with self._errors_translated():
            reply = self._client.chat.completions.parse(
                model=self._model,
                messages=[
                    {"role": "system", "content": instructions},
                    {"role": "user", "content": text},
                ],
                response_format=form,
            )
        filled = reply.choices[0].message.parsed if reply.choices else None
        if filled is None:
            raise AIError(f"{self.name} didn't fill in the form")
        return filled

    @contextmanager
    def _errors_translated(self) -> Generator[None]:
        try:
            yield
        except ApiError as error:
            # Never the error's own text: it can repeat what was sent, or part of the key.
            status = getattr(error, "status_code", None)
            message = f"{self.name} failed: {type(error).__name__}, status {status}"
            log.warning(message)
            raise AIError(message) from None
        except ValidationError:
            # Its text repeats what the model wrote.
            message = f"{self.name} answered in another shape"
            log.warning(message)
            raise AIError(message) from None


def connect(settings: Settings, name: str, timeout: float = 20) -> ModelClient:
    """`name` is such as "gemini:gemini-embedding-001"."""
    provider, _ = split_model(name)
    client = ApiClient(
        api_key=settings.key_of(provider),
        base_url=PROVIDERS[provider],
        timeout=timeout,  # Someone is waiting. The library's own limit is 10 minutes.
        max_retries=2,
    )
    return ModelClient(client, name)
