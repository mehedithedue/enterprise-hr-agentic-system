"""Saved chats, with a fake engine in place of the assistant."""

import json
from collections.abc import Callable
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.agent.engine import Failed, Source, Text, TicketOffer
from app.main import create_app
from app.models import (
    AuditRecord,
    AuditResult,
    Chat,
    ChatMessage,
    MessageSource,
    Ticket,
    TicketCategory,
)
from app.services.chats import ChatService
from app.services.permissions import Actor
from app.settings import Settings
from tests.conftest import SignIn
from tests.fakes import FakeEngine
from tests.pdfs import make_pdf

CHATS = "/api/chats"


def start(client: TestClient) -> str:
    response = client.post(CHATS)
    assert response.status_code == 201
    return f"{CHATS}/{response.json()['id']}"


def ask(client: TestClient, chat: str, text: str = "Hi there"):
    return client.post(f"{chat}/messages", json={"text": text})


def texts(client: TestClient, chat: str) -> list[tuple[str, str, str | None]]:
    """Who said it, what, and how the answer ended."""
    return [
        (m["role"], "".join(p.get("text", "") for p in m["parts"]), m["metadata"]["status"])
        for m in client.get(chat).json()["messages"]
    ]


def test_an_answer_is_streamed_and_saved(sign_in: SignIn, engine_of_chat: FakeEngine):
    sara = sign_in("sara")
    chat = start(sara)

    response = ask(sara, chat, "  Hi there ")

    assert response.headers["content-type"].startswith("text/event-stream")
    lines = [line for line in response.text.split("\n\n") if "text-delta" in line]
    assert [json.loads(line[6:])["delta"] for line in lines] == ["Hello ", "there."]
    assert [str(asked) for asked in engine_of_chat.asked[0]] == [chat.split("/")[-1], "Hi there"]
    assert texts(sara, chat) == [("user", "Hi there", None), ("assistant", "Hello there.", "done")]


def test_a_reopened_message_looks_like_the_stream(sign_in: SignIn):
    sara = sign_in("sara")
    chat = start(sara)
    ask(sara, chat)

    reopened = sara.get(chat).json()

    assert reopened["id"] == chat.split("/")[-1]
    assert reopened["title"] == "Hi there"
    answer = reopened["messages"][1]
    assert set(answer) == {"id", "role", "parts", "metadata"}
    assert answer["parts"] == [{"type": "text", "text": "Hello there."}]


def test_a_chat_survives_a_restart(url: str, sign_in: SignIn):
    sara = sign_in("sara")
    chat = start(sara)
    ask(sara, chat)
    before = sara.get(chat).json()

    restarted = TestClient(
        create_app(Settings(_env_file=None, database_url=url)), base_url="https://testserver"
    )
    restarted.cookies = sara.cookies

    assert restarted.get(chat).json() == before


def test_the_list_has_my_chats_with_the_latest_first(sign_in: SignIn):
    sara = sign_in("sara")
    first, second = start(sara), start(sara)
    start(sara)  # Nothing was asked, so it isn't listed
    ask(sara, first, "How much annual leave do I have left, and can I carry it into next year?")
    ask(sara, second, "Second")
    ask(sara, first, "And sick leave?")

    listed = sara.get(CHATS).json()

    assert listed["next_cursor"] is None
    assert [item["title"] for item in listed["items"]] == [
        "How much annual leave do I have left, and can I carry it…",  # The first question
        "Second",
    ]
    assert set(listed["items"][0]) == {"id", "title", "updated_at"}
    assert sign_in("maya").get(CHATS).json()["items"] == []


@pytest.mark.parametrize("text", ["", "   ", "x" * 4001])
def test_an_empty_or_very_long_message_is_refused(
    sign_in: SignIn, engine_of_chat: FakeEngine, text: str
):
    sara = sign_in("sara")
    chat = start(sara)

    assert ask(sara, chat, text).status_code == 422
    assert engine_of_chat.asked == []
    assert sara.get(chat).json()["messages"] == []


def test_the_browser_cannot_send_history_or_a_person(sign_in: SignIn):
    sara = sign_in("sara")
    chat = start(sara)

    for extra in ({"messages": []}, {"employee_id": str(uuid4())}):
        body = {"text": "Hi"} | extra
        assert sara.post(f"{chat}/messages", json=body).status_code == 422


@pytest.mark.parametrize("name", ["omar", "maya", "hana", "alex"])
def test_nobody_else_can_use_a_chat(
    session: Session, sign_in: SignIn, engine_of_chat: FakeEngine, name: str
):
    sara, other = sign_in("sara"), sign_in(name)
    chat = start(sara)
    ask(sara, chat)
    engine_of_chat.asked.clear()

    for address in (chat, f"{CHATS}/{uuid4()}"):
        refusals = [other.get(address), ask(other, address), other.delete(address)]
        # Before the stream starts, so it is a normal refusal and not a broken answer.
        assert [r.status_code for r in refusals] == [404, 404, 404]
        assert refusals[1].json()["error"]["code"] == "not_found"

    assert engine_of_chat.asked == []
    assert len(texts(sara, chat)) == 2
    denied = select(AuditRecord.action).filter_by(result=AuditResult.DENIED)
    assert sorted(session.scalars(denied)) == ["chat.delete"] * 2 + ["chat.use"] * 4


def test_a_deleted_chat_is_gone_with_its_messages(session: Session, sign_in: SignIn):
    sara = sign_in("sara")
    chat = start(sara)
    ask(sara, chat, "My salary is a secret")

    assert sara.delete(chat).status_code == 204

    assert sara.get(chat).status_code == 404
    assert session.scalars(select(Chat)).all() == []
    assert session.scalars(select(ChatMessage)).all() == []
    record = session.scalars(select(AuditRecord).filter_by(action="chat.delete")).first()
    assert record is not None and record.result == AuditResult.ALLOWED
    assert record.reason is None  # Never what was in it


def test_a_failed_answer_is_saved_as_failed_with_its_text(
    sign_in: SignIn, engine_of_chat: FakeEngine
):
    sara = sign_in("sara")
    chat = start(sara)

    engine_of_chat.parts = (Text("You have"), Failed("It was cut short."))
    ask(sara, chat)
    engine_of_chat.parts = (Text("A bug"), ValueError("net pay is 4720.00"))
    response = ask(sara, chat)

    assert "4720" not in response.text
    answers = [message for message in texts(sara, chat) if message[0] == "assistant"]
    assert answers == [("assistant", "You have", "failed"), ("assistant", "A bug", "failed")]


Chats = Callable[[str], ChatService]


@pytest.fixture
def chats(session: Session, actor: Callable[[str], Actor]) -> Chats:
    return lambda name: ChatService(session, actor(name))


def test_a_stopped_answer_keeps_the_text_so_far(chats: Chats):
    service = chats("sara")
    chat = service.create()
    answer = service.answer(chat.id, "Hi", FakeEngine(Text("One. "), Text("Two. ")))
    next(answer)

    answer.close()

    question, saved = service.get(chat.id).messages
    assert (question.text, question.status) == ("Hi", None)
    assert (saved.text, saved.status) == ("One. ", "stopped")


def test_an_answer_to_a_chat_deleted_meanwhile_is_dropped(chats: Chats, session: Session):
    service = chats("sara")
    chat = service.create()
    answer = service.answer(chat.id, "Hi", FakeEngine(Text("One. "), Text("Two. ")))
    next(answer)
    service.delete(chat.id)

    assert list(answer) == [Text("Two. ")]
    assert session.scalars(select(ChatMessage)).all() == []


def test_no_transaction_is_open_while_the_engine_works(chats: Chats, session: Session):
    service = chats("sara")
    chat = service.create()
    open_while_working = []

    class Watching(FakeEngine):
        def run(self, chat_id, text):
            for part in super().run(chat_id, text):
                open_while_working.append(session.in_transaction())
                yield part

    list(service.answer(chat.id, "Hi", Watching(Text("One. "), Text("Two. "))))

    assert open_while_working == [False, False]


def publish(hana: TestClient, title: str = "Layoffs", readers: str = "managers") -> str:
    details = {
        "title": title,
        "category": "other",
        "version": "1.0",
        "effective_date": "2027-01-01",
        "readers": readers,
    }
    pdf = make_pdf("# 3. Minimum Notice\nGive 8 weeks.")
    created = hana.post("/api/policies", data=details, files={"pdf": ("a.pdf", pdf)})
    policy_id = created.json()["id"]
    assert hana.post(f"/api/policies/{policy_id}/publish").status_code == 200
    return policy_id


def source(policy_id: str, marker: int = 1) -> Source:
    policy = UUID(policy_id)
    return Source(uuid4(), marker, policy, "Layoffs", None, "1.0", "3", "Minimum Notice", 1)


def test_a_reopened_answer_has_the_same_sources_as_the_stream(
    sign_in: SignIn, engine_of_chat: FakeEngine
):
    hana, maya = sign_in("hana"), sign_in("maya")
    engine_of_chat.parts = (source(publish(hana)), Text("Give 8 weeks [1]."))
    chat = start(maya)

    lines = ask(maya, chat).text.split("\n\n")

    [streamed] = [json.loads(line[6:]) for line in lines if "source-document" in line]
    answer = maya.get(chat).json()["messages"][1]
    assert answer["parts"] == [streamed, {"type": "text", "text": "Give 8 weeks [1]."}]


def lose_access(hana: TestClient, policy_id: str, how: str) -> None:
    url = f"/api/policies/{policy_id}"
    if how == "readers":
        assert hana.patch(url, json={"readers": "hr"}).status_code == 200
    else:
        assert hana.post(f"{url}/retire").status_code == 200


@pytest.mark.parametrize("how", ["readers", "retired"])
def test_an_old_answer_is_gone_when_its_policy_is(
    sign_in: SignIn, engine_of_chat: FakeEngine, how: str
):
    hana, maya = sign_in("hana"), sign_in("maya")
    open_policy, private = publish(hana, "Open", "everyone"), publish(hana)
    chat = start(maya)
    engine_of_chat.parts = (source(open_policy), source(private, 2), Text("Give 8 weeks [1]."))
    ask(maya, chat, "How much notice?")
    engine_of_chat.parts = (source(open_policy), Text("Yes [1]."))
    ask(maya, chat, "Something open?")

    lose_access(hana, private, how)

    reopened = maya.get(chat)
    assert "8 weeks" not in reopened.text and "Minimum Notice" in reopened.text
    hidden = reopened.json()["messages"][1]
    assert hidden["parts"] == []
    assert hidden["metadata"] == {"status": "unavailable"}
    statuses = [message["metadata"]["status"] for message in reopened.json()["messages"]]
    assert statuses == [None, "unavailable", None, "done"]


def test_a_stopped_answer_keeps_its_sources(chats: Chats, sign_in: SignIn):
    """Otherwise its text would stay readable after the person loses the policy."""
    private = source(publish(sign_in("hana")))
    service = chats("maya")
    chat = service.create()
    answer = service.answer(chat.id, "Hi", FakeEngine(private, Text("Give 8 "), Text("weeks")))
    next(answer), next(answer)

    answer.close()

    _, saved = service.get(chat.id).messages
    assert (saved.text, saved.status) == ("Give 8 ", "stopped")
    assert [s.id for s in saved.sources] == [private.id]


def test_deleting_a_chat_deletes_its_sources(
    session: Session, sign_in: SignIn, engine_of_chat: FakeEngine
):
    maya = sign_in("maya")
    engine_of_chat.parts = (source(publish(sign_in("hana"))), Text("Give 8 weeks [1]."))
    chat = start(maya)
    ask(maya, chat)

    assert maya.delete(chat).status_code == 204
    assert session.scalars(select(MessageSource)).all() == []


def test_a_reopened_answer_still_offers_a_ticket_and_created_none(
    session: Session, sign_in: SignIn, engine_of_chat: FakeEngine
):
    sara = sign_in("sara")
    before = len(session.scalars(select(Ticket)).all())
    engine_of_chat.parts = (Text("I'm not sure."), TicketOffer(TicketCategory.POLICY))
    chat = start(sara)
    ask(sara, chat)

    assert sara.get(chat).json()["messages"][1]["parts"] == [
        {"type": "text", "text": "I'm not sure."},
        {"type": "data-ticket-offer", "data": {"category": "policy"}},
    ]
    assert len(session.scalars(select(Ticket)).all()) == before
