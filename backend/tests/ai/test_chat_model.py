"""The assistant's model: when it fails the backup answers, and when that fails we stay polite."""

import json
import logging
from functools import partial

import httpx2
import pytest
from openai import OpenAI

from app.ai.agent.answering import SORRY, AnsweringModel
from app.ai.ports import Message, Reply
from app.ai.setup import make_answering_model
from app.settings import Settings
from tests.fakes import FakeChatModel

QUESTION = [
    Message("system", "You help with HR."),
    Message("user", "private question"),
]


@pytest.fixture
def main() -> FakeChatModel:
    return FakeChatModel("fake:main", "From the main model.")


@pytest.fixture
def backup() -> FakeChatModel:
    return FakeChatModel("fake:backup", "From the backup.")


def test_the_main_model_answers_and_the_backup_is_not_asked(
    main: FakeChatModel, backup: FakeChatModel
):
    reply = AnsweringModel(main, backup).reply(QUESTION)

    assert reply == Reply("From the main model.", "fake:main")
    assert backup.asked == []


def test_the_backup_gets_the_same_question_and_the_reply_names_it(
    main: FakeChatModel, backup: FakeChatModel, caplog: pytest.LogCaptureFixture
):
    main.broken = True

    with caplog.at_level(logging.WARNING):
        reply = AnsweringModel(main, backup).reply(QUESTION)

    assert reply == Reply("From the backup.", "fake:backup")
    assert backup.asked == [QUESTION]
    assert "fake:backup" in caplog.text
    assert "private question" not in caplog.text


def test_the_reply_is_polite_when_both_fail(main: FakeChatModel, backup: FakeChatModel):
    main.broken = backup.broken = True

    assert AnsweringModel(main, backup).reply(QUESTION) == Reply(SORRY, None)


def test_the_reply_is_polite_without_a_backup(main: FakeChatModel):
    main.broken = True

    assert AnsweringModel(main).reply(QUESTION) == Reply(SORRY, None)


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


def written(text: str | None) -> httpx2.Response:
    message = {"role": "assistant", "content": text}
    choice = {"index": 0, "finish_reason": "stop", "message": message}
    body = {"id": "1", "object": "chat.completion", "created": 1, "model": "m"}
    return httpx2.Response(200, json=body | {"choices": [choice]})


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


def test_a_question_reaches_the_provider_and_its_text_comes_back(monkeypatch):
    providers = Providers(groq=written("You have 17 days."), openai=failing(500))

    reply = connected(monkeypatch, providers).reply(QUESTION)

    assert reply == Reply("You have 17 days.", "groq:main-model")
    assert providers.bodies == [
        {
            "model": "main-model",
            "messages": [
                {"role": "system", "content": "You help with HR."},
                {"role": "user", "content": "private question"},
            ],
        }
    ]


@pytest.mark.parametrize("problem", [failing(500), httpx2.ReadTimeout("internal detail")])
def test_a_provider_that_fails_or_hangs_gets_one_retry_then_the_backup(monkeypatch, problem):
    providers = Providers(groq=problem, openai=written("Hello."))

    reply = connected(monkeypatch, providers).reply(QUESTION)

    assert reply == Reply("Hello.", "openai:backup-model")
    assert [host for host, _ in providers.asked] == ["api.groq.com"] * 2 + ["api.openai.com"]


def test_the_backup_takes_over_when_every_key_is_out_of_credit(monkeypatch):
    providers = Providers(groq=failing(429, "insufficient_quota"), openai=written("Hello."))

    reply = connected(monkeypatch, providers).reply(QUESTION)

    assert reply.model == "openai:backup-model"
    assert list(dict.fromkeys(key for _, key in providers.asked)) == [
        "first",
        "second",
        "backup-key",
    ]


@pytest.mark.parametrize("nothing", [None, "", "  "])
def test_an_empty_answer_counts_as_a_failure(monkeypatch, nothing: str | None):
    providers = Providers(groq=written(nothing), openai=written("Hello."))

    assert connected(monkeypatch, providers).reply(QUESTION).model == "openai:backup-model"


def test_a_forced_failure_of_everything_is_polite_and_shows_no_details(monkeypatch, caplog):
    providers = Providers(groq=failing(500), openai=failing(401))

    with caplog.at_level(logging.WARNING):
        reply = connected(monkeypatch, providers).reply(QUESTION)

    assert reply == Reply(SORRY, None)
    for hidden in ("internal detail", "private question", "backup-key"):
        assert hidden not in reply.text + caplog.text
