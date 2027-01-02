"""Follow-up questions: what the assistant remembers of a chat, and what it must not."""

import json
from collections.abc import Callable
from typing import Any
from uuid import UUID, uuid4

import pytest
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.ai.agent.answering import AnsweringModel
from app.ai.agent.engine import Part, Text
from app.ai.agent.python_engine import PythonEngine, Service, Understood
from app.ai.rag.embedding.index import PolicyIndex
from app.services.chats import ChatService
from app.services.permissions import Actor
from tests.conftest import SignIn
from tests.fakes import FakeEmbedder, FakeEngine, FakeLanguageModel
from tests.test_chats import lose_access, publish, source

FULL_QUESTION = "How many weeks is the minimum notice?"


class Conversation:
    """One person's chat. Earlier turns are played, and `ask` uses the real engine."""

    def __init__(self, session: Session, actor: Actor, index: PolicyIndex) -> None:
        self._session, self._actor, self._index = session, actor, index
        self.chats = ChatService(session, actor)
        self.id = self.chats.create().id

    def was(self, question: str, *answer: Part) -> None:
        list(self.chats.answer(self.id, question, FakeEngine(*answer)))

    def ask(self, text: str, model: FakeLanguageModel, chat_id: UUID | None = None) -> list[Part]:
        engine = PythonEngine(AnsweringModel(model), self._index, self._session, self._actor)
        if chat_id:
            return list(engine.run(chat_id, text))
        return list(self.chats.answer(self.id, text, engine))


Talk = Callable[[str], Conversation]


@pytest.fixture
def talk(session: Session, actor: Callable[[str], Actor], index: PolicyIndex) -> Talk:
    return lambda name: Conversation(session, actor(name), index)


def model_that_understands(
    request: str = FULL_QUESTION, service: Service = Service.POLICIES
) -> FakeLanguageModel:
    form = Understood(request=request, service=service)
    return FakeLanguageModel("fake:model", "8 weeks [1].", form=form)


def read_by_the_form(model: FakeLanguageModel) -> Any:
    [(_, text)] = model.asked_to_fill_in
    return json.loads(text)


def read_by_the_writer(model: FakeLanguageModel) -> str:
    [messages] = model.asked_to_write
    return messages[-1].text


def test_a_follow_up_is_searched_and_answered_as_a_full_question(
    talk: Talk, sign_in: SignIn, embedder: FakeEmbedder
):
    publish(sign_in("hana"))
    chat = talk("maya")
    chat.was("What is the minimum notice?", Text("There is one. "), Text("Ask me more."))
    model = model_that_understands()

    parts = chat.ask("and how many weeks?", model)

    assert read_by_the_form(model)["message"] == "and how many weeks?"
    assert read_by_the_form(model)["earlier"] == [
        {"from": "user", "text": "What is the minimum notice?"},
        {"from": "assistant", "text": "There is one. Ask me more."},
    ]
    assert embedder.asked[-1] == FULL_QUESTION
    assert json.loads(read_by_the_writer(model))["question"] == FULL_QUESTION
    assert Text("8 weeks [1].") in parts


def test_an_old_answer_is_never_evidence_for_a_new_one(talk: Talk, sign_in: SignIn):
    """The one who writes gets the full question and what was found now, and nothing else."""
    publish(sign_in("hana"))
    chat = talk("maya")
    chat.was("What is the minimum notice?", Text("It is 99 weeks."))
    model = model_that_understands()

    chat.ask("and how many weeks?", model)

    assert "99" not in read_by_the_writer(model)


@pytest.mark.parametrize("request_", ["Something else", "", "  "])
def test_the_first_message_keeps_the_persons_own_words(talk: Talk, request_: str):
    model = model_that_understands(request_, Service.LEAVE_BALANCE)

    talk("sara").ask("How much leave do I have?", model)

    assert "earlier" not in read_by_the_form(model)
    assert json.loads(read_by_the_writer(model))["question"] == "How much leave do I have?"


def test_a_follow_up_without_a_full_question_keeps_the_persons_own_words(talk: Talk):
    chat = talk("sara")
    chat.was("How much annual leave do I have?", Text("20 days."))
    model = model_that_understands("  ", Service.LEAVE_BALANCE)

    chat.ask("and sick leave?", model)

    assert json.loads(read_by_the_writer(model))["question"] == "and sick leave?"


@pytest.mark.parametrize("how", ["readers", "retired"])
def test_an_answer_from_a_policy_that_was_lost_never_reaches_the_model_again(
    talk: Talk, sign_in: SignIn, how: str
):
    hana = sign_in("hana")
    private = publish(hana)
    chat = talk("maya")
    chat.was("How much notice?", source(private), Text("Give 8 weeks [1]."))
    chat.was("Thanks", Text("You're welcome."))

    lose_access(hana, private, how)
    model = model_that_understands()
    chat.ask("and for managers?", model)

    assert [message["text"] for message in read_by_the_form(model)["earlier"]] == [
        "How much notice?",
        "Thanks",
        "You're welcome.",
    ]


def test_only_the_last_twelve_messages_are_remembered(talk: Talk):
    chat = talk("sara")
    for number in range(7):
        chat.was(f"Question {number}", Text(f"Answer {number}"))
    model = model_that_understands(service=Service.UNRELATED)

    chat.ask("and now?", model)

    earlier = [message["text"] for message in read_by_the_form(model)["earlier"]]
    assert len(earlier) == 12
    assert (earlier[0], earlier[-1]) == ("Question 1", "Answer 6")


def test_an_answer_without_text_is_left_out(talk: Talk):
    chat = talk("sara")
    chat.was("Hello?")
    model = model_that_understands(service=Service.UNRELATED)

    chat.ask("Anyone?", model)

    assert read_by_the_form(model)["earlier"] == [{"from": "user", "text": "Hello?"}]


def test_nothing_is_remembered_from_another_persons_chat(talk: Talk):
    """The route refuses this already. The engine doesn't count on it."""
    sara, omar = talk("sara"), talk("omar")
    sara.was("My salary is a secret", Text("I won't tell."))
    sara.was("Good", Text("Yes."))
    model = model_that_understands(service=Service.UNRELATED)

    omar.ask("What did they say?", model, chat_id=sara.id)
    omar.ask("And here?", model, chat_id=uuid4())

    assert all("earlier" not in json.loads(text) for _, text in model.asked_to_fill_in)


def test_no_transaction_is_open_while_the_model_reads_the_chat(talk: Talk, session: Session):
    open_while_reading = []

    class Watching(FakeLanguageModel):
        def fill_in[T: BaseModel](self, instructions: str, text: str, form: type[T]) -> T:
            open_while_reading.append(session.in_transaction())
            return super().fill_in(instructions, text, form)

    chat = talk("sara")
    chat.was("Hello?", Text("Hi."))
    chat.ask("And?", Watching(form=Understood(request="x", service=Service.UNRELATED)))

    assert open_while_reading == [False]
