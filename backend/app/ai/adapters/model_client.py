"""The one place that sends requests to a company that runs models."""

import logging
from collections.abc import Callable, Generator, Sequence
from contextlib import contextmanager
from itertools import batched

# This library is only the client. Every provider in PROVIDERS accepts its requests, so a provider
# is an address, a key and a model name.
from openai import APIStatusError as ApiRefusal
from openai import OpenAI as ApiClient
from openai import OpenAIError as ApiError
from pydantic import BaseModel, ValidationError

from app.ai.ports import AIError, Message
from app.settings import PROVIDERS, Settings, split_model

log = logging.getLogger(__name__)

# Providers limit how much fits in one request. 100 full sections stay below the limits we know.
BATCH = 100

# Not allowed, no access, or out of credit or requests. Another key can help.
KEY_PROBLEMS = {401, 403, 429}


class ModelClient:
    """One model at one provider, with one client for each key.

    When a key is refused or out of credit, it goes on with the next one. That is safe for
    embeddings too, because the model stays the same.
    """

    def __init__(self, clients: Sequence[ApiClient], name: str) -> None:
        self.name = name
        self._clients = clients
        self._working = 0  # The key that worked last, so an empty one isn't asked every time
        self._model = split_model(name)[1]

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        return [v for batch in batched(texts, BATCH, strict=False) for v in self._embed(batch)]

    def _embed(self, texts: Sequence[str]) -> list[list[float]]:
        with self._errors_translated():
            reply = self._with_a_working_key(
                lambda client: client.embeddings.create(model=self._model, input=list(texts))
            )
        if len(reply.data) != len(texts):
            raise AIError(f"{self.name} left out a vector")
        return [e.embedding for e in sorted(reply.data, key=lambda e: e.index)]

    def fill_in[T: BaseModel](self, instructions: str, text: str, form: type[T]) -> T:
        with self._errors_translated():
            reply = self._with_a_working_key(
                lambda client: client.chat.completions.parse(
                    model=self._model,
                    messages=[
                        {"role": "system", "content": instructions},
                        {"role": "user", "content": text},
                    ],
                    response_format=form,
                )
            )
        filled = reply.choices[0].message.parsed if reply.choices else None
        if filled is None:
            raise AIError(f"{self.name} didn't fill in the form")
        return filled

    def write(self, messages: Sequence[Message]) -> Generator[str]:
        started = False
        with self._errors_translated():
            stream = self._with_a_working_key(
                lambda client: client.chat.completions.create(
                    model=self._model,
                    messages=[{"role": m.role, "content": m.text} for m in messages],
                    stream=True,
                )
            )
            with stream:  # So that Stop also ends the work at the provider
                for chunk in stream:
                    piece = chunk.choices[0].delta.content if chunk.choices else None
                    if not started:
                        piece = (piece or "").lstrip()
                    if piece:
                        started = True
                        yield piece
        if not started:
            raise AIError(f"{self.name} gave an empty answer")

    def _with_a_working_key[T](self, ask: Callable[[ApiClient], T]) -> T:
        count, start = len(self._clients), self._working
        for tried in range(1, count + 1):
            place = (start + tried - 1) % count
            try:
                reply = ask(self._clients[place])
            except ApiRefusal as error:
                if not _is_about_the_key(error) or tried == count:
                    raise
                why = "is out of credit" if error.code == "insufficient_quota" else "was refused"
                log.warning(f"{self.name}: key {place + 1} of {count} {why}. Trying the next one")
            else:
                self._working = place
                return reply
        raise AIError(f"{self.name} has no key")

    @contextmanager
    def _errors_translated(self) -> Generator[None]:
        try:
            yield
        except ApiError as error:
            # Never the error's own text: it can repeat what was sent, or part of the key.
            status = getattr(error, "status_code", None)
            empty = getattr(error, "code", None) == "insufficient_quota"
            why = ", out of credit" if empty else ""
            message = f"{self.name} failed: {type(error).__name__}, status {status}{why}"
            log.warning(message)
            raise AIError(message) from None
        except ValidationError:
            # Its text repeats what the model wrote.
            message = f"{self.name} answered in another shape"
            log.warning(message)
            raise AIError(message) from None


def _is_about_the_key(error: ApiRefusal) -> bool:
    # Gemini and xAI call a wrong key a bad request, so only their text tells the difference.
    wrong_key = error.status_code == 400 and "api key" in str(error.body).lower()
    return wrong_key or error.status_code in KEY_PROBLEMS


def connect(settings: Settings, name: str, timeout: float = 20, retries: int = 2) -> ModelClient:
    """`name` is such as "gemini:gemini-embedding-001". The time limit is for each try."""
    provider, _ = split_model(name)
    clients = [
        ApiClient(
            api_key=key,
            base_url=PROVIDERS[provider].address,
            timeout=timeout,  # Someone is waiting. The library's own limit is 10 minutes.
            max_retries=retries,
        )
        for key in settings.keys_of(provider)
    ]
    return ModelClient(clients, name)
