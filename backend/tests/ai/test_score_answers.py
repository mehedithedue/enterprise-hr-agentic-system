"""Scoring the assistant's answers, with a fake model."""

import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.ai.agent.answering import AnsweringModel
from app.ai.agent.policy_answers import NO_ANSWER
from app.ai.agent.python_engine import Service, Understood
from app.ai.evals.policy_questions import Answer, PolicyQuestion
from app.ai.evals.score_answers import Result, score, summary
from app.ai.rag.embedding.index import PolicyIndex
from app.ai.rag.embedding.reindex import make_searchable
from app.models import Role
from app.seeders.policies import add_policies
from tests.fakes import FakeLanguageModel

NOTES = PolicyQuestion(
    "HR-LEAVE-003 medical notes", Role.EMPLOYEE, (Answer("HR-LEAVE-003", "4", "No note is needed"),)
)
ELSEWHERE = PolicyQuestion(NOTES.text, Role.EMPLOYEE, (Answer("HR-CON-001", "1", "x"),))
NO_POLICY = PolicyQuestion("sick leave on the moon", Role.EMPLOYEE)
HIDDEN = PolicyQuestion("HR-INT-001", Role.EMPLOYEE)
WEATHER = PolicyQuestion("Will it rain?", Role.EMPLOYEE, about_company=False)


@pytest.fixture
def ready(session: Session, index: PolicyIndex) -> PolicyIndex:
    add_policies(session)
    make_searchable(session, index)
    return index


def run(
    engine: Engine,
    index: PolicyIndex,
    *questions: PolicyQuestion,
    writes: str,
    service: Service = Service.POLICIES,
) -> list[Result]:
    form = Understood(request="x", service=service)
    model = AnsweringModel(FakeLanguageModel("fake:model", writes, form=form))
    return score(engine, index, model, questions)


def test_an_answer_is_right_when_it_names_the_right_section(engine: Engine, ready: PolicyIndex):
    [right, wrong] = run(engine, ready, NOTES, ELSEWHERE, writes="No note for 3 days [1].")

    assert right.named == ["HR-LEAVE-003 section 4"]  # Only the one it points to
    assert (right.right, right.offered_ticket) == (True, False)
    assert not wrong.right


def test_giving_up_is_right_only_without_an_answer(engine: Engine, ready: PolicyIndex):
    results = run(engine, ready, NOTES, NO_POLICY, HIDDEN, writes=NO_ANSWER)

    assert [result.right for result in results] == [False, True, True]
    assert summary(results) == {
        "with_answer": 1,
        "named_the_right_section": 0,
        "without_answer": 2,
        "offered_a_ticket": 2,
        "not_about_the_company": 0,
        "politely_declined": 0,
        "failed": 0,
    }


def test_making_something_up_is_wrong(engine: Engine, ready: PolicyIndex):
    [result] = run(engine, ready, NO_POLICY, writes="You get 3 moon days [1].")

    assert not result.right


def test_small_talk_in_place_of_a_ticket_is_wrong(engine: Engine, ready: PolicyIndex):
    """The whole assistant is scored, so choosing the wrong service counts too."""
    [result] = run(engine, ready, NO_POLICY, writes="Hi there!", service=Service.NONE)

    assert not result.right


def test_a_polite_no_is_right_only_when_it_is_not_about_the_company(
    engine: Engine, ready: PolicyIndex
):
    results = run(engine, ready, WEATHER, NO_POLICY, writes="x", service=Service.UNRELATED)

    assert [result.right for result in results] == [True, False]
    counts = summary(results)
    assert (counts["without_answer"], counts["offered_a_ticket"]) == (1, 0)
    assert (counts["not_about_the_company"], counts["politely_declined"]) == (1, 1)


def test_a_ticket_about_the_weather_is_wrong(engine: Engine, ready: PolicyIndex):
    [result] = run(engine, ready, WEATHER, writes=NO_ANSWER)

    assert result.offered_ticket and not result.right


def test_a_model_that_fails_is_counted_apart(engine: Engine, ready: PolicyIndex):
    model = FakeLanguageModel("fake:model")
    model.broken = True

    results = score(engine, ready, AnsweringModel(model), [NO_POLICY])

    assert summary(results)["failed"] == 1
    assert not results[0].right
