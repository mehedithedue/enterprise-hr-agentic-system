"""Calling a provider, with a made-up server in place of the real one."""

import json
import logging

import httpx2
import pytest
from openai import OpenAI
from pydantic import BaseModel

from app.ai.adapters.model_client import BATCH, ModelClient, connect
from app.ai.ports import AIError
from app.settings import Settings


def model(answer) -> ModelClient:
    http = httpx2.Client(transport=httpx2.MockTransport(answer))
    client = OpenAI(api_key="secret-key", http_client=http, max_retries=0)
    return ModelClient([client], "groq:some/model:v1")


def reply(vectors: list[list[float]]) -> httpx2.Response:
    data = [{"object": "embedding", "index": i, "embedding": v} for i, v in enumerate(vectors)]
    usage = {"prompt_tokens": 1, "total_tokens": 1}
    # Backwards, because only `index` promises the order.
    body = {"object": "list", "model": "m", "data": data[::-1], "usage": usage}
    return httpx2.Response(200, json=body)


def test_long_lists_are_sent_in_batches_and_keep_their_order():
    sizes = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        assert body["model"] == "some/model:v1"
        sizes.append(len(body["input"]))
        return reply([[float(text), 1.0] for text in body["input"]])

    vectors = model(answer).embed([str(n) for n in range(BATCH + 1)])

    assert [vector[0] for vector in vectors] == list(range(BATCH + 1))
    assert sizes == [BATCH, 1]


def test_an_answer_with_a_vector_missing_is_an_error():
    with pytest.raises(AIError):
        model(lambda _: reply([[1.0]])).embed(["one", "two"])


@pytest.mark.parametrize("status", [400, 401, 429, 500])
def test_a_failure_is_our_own_error_without_details(status: int, caplog):
    def answer(_: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(status, json={"error": {"message": "private text secret-key"}})

    with caplog.at_level(logging.WARNING), pytest.raises(AIError) as failed:
        model(answer).embed(["private text"])

    assert str(status) in caplog.text
    for hidden in ("private text", "secret-key"):
        assert hidden not in caplog.text + str(failed.value)


@pytest.mark.parametrize(
    ("name", "host"),
    [
        ("openai:some-model", "api.openai.com"),
        ("gemini:some-model", "generativelanguage.googleapis.com"),
        ("groq:some-model", "api.groq.com"),
        ("xai:some-model", "api.x.ai"),
    ],
)
def test_each_provider_gets_only_its_own_key(name: str, host: str, monkeypatch):
    keys = {f"{p}_api_key": f"{p}-key" for p in ("openai", "gemini", "groq", "xai")}
    made = {}
    monkeypatch.setattr(
        "app.ai.adapters.model_client.ApiClient", lambda **options: made.update(options)
    )

    connect(Settings(_env_file=None, **keys), name)

    assert host in made["base_url"]
    assert made["api_key"] == name.split(":")[0] + "-key"


def with_keys(answers: dict[str, httpx2.Response], used: list[str]) -> ModelClient:
    """A client with one key for each answer."""

    def answer(request: httpx2.Request) -> httpx2.Response:
        key = request.headers["authorization"].removeprefix("Bearer ")
        used.append(key)
        return answers[key]

    http = httpx2.Client(transport=httpx2.MockTransport(answer))
    clients = [OpenAI(api_key=key, http_client=http, max_retries=0) for key in answers]
    return ModelClient(clients, "openai:some-model")


def refusal(status: int, code: str = "other") -> httpx2.Response:
    return httpx2.Response(status, json={"error": {"message": "private text", "code": code}})


@pytest.mark.parametrize("status", [401, 403, 429])
def test_the_next_key_is_used_when_one_is_refused_or_empty(status: int, caplog):
    used: list[str] = []
    client = with_keys(
        {"first-key": refusal(status, "insufficient_quota"), "second-key": reply([[1.0]])}, used
    )

    with caplog.at_level(logging.WARNING):
        assert client.embed(["one"]) == [[1.0]]
        assert client.embed(["one"]) == [[1.0]]

    assert used == ["first-key", "second-key", "second-key"]  # The empty one isn't asked again
    assert "key 1 of 2" in caplog.text
    assert "out of credit" in caplog.text
    for hidden in ("first-key", "second-key", "private text"):
        assert hidden not in caplog.text


@pytest.mark.parametrize(
    "body",
    [
        {"code": "invalid-argument", "error": "Incorrect API key provided."},
        [{"error": {"code": 400, "message": "Please pass a valid API key"}}],
    ],
)
def test_some_providers_call_a_wrong_key_a_bad_request(body: object):
    used: list[str] = []
    wrong = httpx2.Response(400, json=body)
    client = with_keys({"first-key": wrong, "second-key": reply([[1.0]])}, used)

    assert client.embed(["one"]) == [[1.0]]
    assert used == ["first-key", "second-key"]


def test_it_is_an_error_when_no_key_works():
    used: list[str] = []
    client = with_keys({"first-key": refusal(429), "second-key": refusal(401)}, used)

    with pytest.raises(AIError):
        client.embed(["one"])

    assert used == ["first-key", "second-key"]


@pytest.mark.parametrize("status", [400, 500])
def test_another_key_is_not_tried_when_the_key_is_not_the_problem(status: int):
    used: list[str] = []
    client = with_keys({"first-key": refusal(status), "second-key": reply([[1.0]])}, used)

    with pytest.raises(AIError):
        client.embed(["one"])

    assert used == ["first-key"]


class Form(BaseModel):
    days: int


def chat(message: dict) -> ModelClient:
    def answer(request: httpx2.Request) -> httpx2.Response:
        sent = json.loads(request.content)
        assert [m["role"] for m in sent["messages"]] == ["system", "user"]
        assert sent["response_format"]["json_schema"]["strict"] is True
        choice = {"index": 0, "finish_reason": "stop", "message": {"role": "assistant"} | message}
        body = {"id": "1", "object": "chat.completion", "created": 1, "model": "m"}
        return httpx2.Response(200, json=body | {"choices": [choice]})

    return model(answer)


def test_a_form_comes_back_filled_in():
    filled = chat({"content": '{"days": 10}'}).fill_in("Read it.", "10 days", Form)

    assert filled == Form(days=10)


@pytest.mark.parametrize(
    "message",
    [
        {"content": "ten days"},
        {"content": '{"days": "many"}'},
        {"content": None, "refusal": "private text"},
    ],
)
def test_an_answer_in_another_shape_is_an_error_without_details(message: dict, caplog):
    with caplog.at_level(logging.WARNING), pytest.raises(AIError) as failed:
        chat(message).fill_in("Read it.", "private text", Form)

    assert "private text" not in caplog.text + str(failed.value)
    assert "many" not in caplog.text + str(failed.value)
