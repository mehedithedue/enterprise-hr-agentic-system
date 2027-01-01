"""The assistant's model: when it fails the backup answers, and when that fails we stay polite."""

import json
import logging
from functools import partial

import httpx2
import pytest
from openai import OpenAI
from pydantic import BaseModel

from app.ai.agent.answering import CUT_SHORT, SORRY, AnsweringModel
from app.ai.agent.engine import Failed, Part, Text
from app.ai.ports import AIError, Message
from app.ai.setup import make_answering_model
from app.settings import Settings
from tests.fakes import FakeLanguageModel


class Form(BaseModel):
    days: int


QUESTION = [
    Message("system", "You help with HR."),
    Message("user", "private question"),
]


@pytest.fixture
def main() -> FakeLanguageModel:
    return FakeLanguageModel("fake:main", "From ", "main.", form=Form(days=1))


@pytest.fixture
def backup() -> FakeLanguageModel:
    return FakeLanguageModel("fake:backup", "From ", "backup.", form=Form(days=2))


def write(model: AnsweringModel) -> tuple[list[Part], str | None]:
    """The parts, and the model that wrote them."""
    parts: list[Part] = []
    writing = model.write(QUESTION)
    while True:
        try:
            parts.append(next(writing))
        except StopIteration as end:
            return parts, end.value


def test_the_main_model_writes_and_the_backup_is_not_asked(
    main: FakeLanguageModel, backup: FakeLanguageModel
):
    assert write(AnsweringModel(main, backup)) == ([Text("From "), Text("main.")], "fake:main")
    assert backup.asked_to_write == []


def test_the_backup_gets_the_same_question_and_is_named(
    main: FakeLanguageModel, backup: FakeLanguageModel, caplog: pytest.LogCaptureFixture
):
    main.broken = True

    with caplog.at_level(logging.WARNING):
        written = write(AnsweringModel(main, backup))

    assert written == ([Text("From "), Text("backup.")], "fake:backup")
    assert backup.asked_to_write == [QUESTION]
    assert "fake:backup" in caplog.text
    assert "private question" not in caplog.text


def test_the_backup_never_goes_on_with_a_half_answer(
    main: FakeLanguageModel, backup: FakeLanguageModel
):
    main.breaks_after = 1

    parts, name = write(AnsweringModel(main, backup))

    assert parts == [Text("From "), Failed(CUT_SHORT)]
    assert name == "fake:main"
    assert backup.asked_to_write == []


def test_it_is_polite_when_both_fail(main: FakeLanguageModel, backup: FakeLanguageModel):
    main.broken = backup.broken = True

    assert write(AnsweringModel(main, backup)) == ([Failed(SORRY)], None)


def test_it_is_polite_without_a_backup(main: FakeLanguageModel):
    main.broken = True

    assert write(AnsweringModel(main)) == ([Failed(SORRY)], None)


def test_stop_ends_the_model_too(main: FakeLanguageModel):
    writing = AnsweringModel(main).write(QUESTION)
    next(writing)

    writing.close()

    assert main.closed


def test_the_backup_fills_in_a_form_too(main: FakeLanguageModel, backup: FakeLanguageModel):
    both = AnsweringModel(main, backup)
    assert both.fill_in("Read it.", "text", Form) == Form(days=1)

    main.broken = True
    assert both.fill_in("Read it.", "text", Form) == Form(days=2)

    backup.broken = True
    with pytest.raises(AIError):
        both.fill_in("Read it.", "text", Form)


# The same with the real adapter, and a made-up server in place of the providers.


class Providers:
    """Answers by host name. Groq is the main provider here, and OpenAI the backup."""

    def __init__(self, groq: httpx2.Response | Exception, openai: httpx2.Response) -> None:
        self._answers = {"api.groq.com": groq, "api.openai.com": openai}
        self.asked: list[tuple[str, str]] = []
        self.bodies: list[dict] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.asked.append((request.url.host, request.headers["authorization"][7:]))
        self.bodies.append(json.loads(request.content))
        answer = self._answers[request.url.host]
        if isinstance(answer, Exception):
            raise answer
        return answer


def written(*pieces: str | None, then: bytes = b"data: [DONE]\n\n") -> httpx2.Response:
    body = b""
    for piece in pieces:
        choice = {"index": 0, "delta": {"content": piece}}
        chunk = {"id": "1", "object": "chat.completion.chunk", "created": 1, "model": "m"}
        body += b"data: " + json.dumps(chunk | {"choices": [choice]}).encode() + b"\n\n"
    headers = {"content-type": "text/event-stream"}
    return httpx2.Response(200, content=body + then, headers=headers)


def failing(status: int, code: str = "other") -> httpx2.Response:
    error = {"message": "internal detail", "code": code}
    return httpx2.Response(status, json={"error": error}, headers={"retry-after-ms": "1"})


def connected(monkeypatch: pytest.MonkeyPatch, providers: Providers) -> AnsweringModel:
    http = httpx2.Client(transport=httpx2.MockTransport(providers))
    monkeypatch.setattr("app.ai.adapters.model_client.ApiClient", partial(OpenAI, http_client=http))
    return make_answering_model(
        Settings(
            _env_file=None,
            chat_model="groq:main-model",
            chat_backup="openai:backup-model",
            groq_api_key="first,second",
            openai_api_key="backup-key",
        )
    )


def test_a_question_reaches_the_provider_and_its_text_arrives_in_pieces(monkeypatch):
    providers = Providers(groq=written(None, "You have ", "17 days."), openai=failing(500))

    parts, name = write(connected(monkeypatch, providers))

    assert (parts, name) == ([Text("You have "), Text("17 days.")], "groq:main-model")
    assert providers.bodies == [
        {
            "model": "main-model",
            "messages": [
                {"role": "system", "content": "You help with HR."},
                {"role": "user", "content": "private question"},
            ],
            "stream": True,
        }
    ]


@pytest.mark.parametrize("problem", [failing(500), httpx2.ReadTimeout("internal detail")])
def test_a_provider_that_fails_or_hangs_gets_one_retry_then_the_backup(monkeypatch, problem):
    providers = Providers(groq=problem, openai=written("Hello."))

    written_by_backup = write(connected(monkeypatch, providers))

    assert written_by_backup == ([Text("Hello.")], "openai:backup-model")
    assert [host for host, _ in providers.asked] == ["api.groq.com"] * 2 + ["api.openai.com"]


def test_the_backup_takes_over_when_every_key_is_out_of_credit(monkeypatch):
    providers = Providers(groq=failing(429, "insufficient_quota"), openai=written("Hello."))

    _, name = write(connected(monkeypatch, providers))

    assert name == "openai:backup-model"
    assert list(dict.fromkeys(key for _, key in providers.asked)) == [
        "first",
        "second",
        "backup-key",
    ]


@pytest.mark.parametrize("nothing", [(), (None,), ("", "  ")])
def test_an_empty_answer_counts_as_a_failure(monkeypatch, nothing: tuple[str | None, ...]):
    providers = Providers(groq=written(*nothing), openai=written("Hello."))

    assert write(connected(monkeypatch, providers)) == ([Text("Hello.")], "openai:backup-model")


def test_an_error_halfway_keeps_the_text_and_shows_no_details(monkeypatch, caplog):
    broken = b'data: {"error": {"message": "internal detail"}}\n\n'
    providers = Providers(groq=written("You have", then=broken), openai=written("Never."))

    with caplog.at_level(logging.WARNING):
        parts, _ = write(connected(monkeypatch, providers))

    assert parts == [Text("You have"), Failed(CUT_SHORT)]
    assert "internal detail" not in caplog.text


def test_a_forced_failure_of_everything_is_polite_and_shows_no_details(monkeypatch, caplog):
    providers = Providers(groq=failing(500), openai=failing(401))

    with caplog.at_level(logging.WARNING):
        assert write(connected(monkeypatch, providers)) == ([Failed(SORRY)], None)

    for hidden in ("internal detail", "private question", "backup-key"):
        assert hidden not in caplog.text
