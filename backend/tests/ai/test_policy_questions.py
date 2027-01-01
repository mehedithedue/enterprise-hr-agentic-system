"""The questions that score policy search. These tests check the questions, not the search."""

from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.evals.policy_questions import QUESTIONS
from app.models import Policy
from app.seeders.policies import add_policies
from app.services.permissions import Action, Actor, Decision, Record, decide


def test_there_are_40_different_questions_and_10_have_no_answer():
    assert len({(q.text, q.asked_by) for q in QUESTIONS}) == len(QUESTIONS) == 40
    assert len([q for q in QUESTIONS if not q.answers]) == 10
    assert [q.text for q in QUESTIONS if not q.about_company] == [
        "What will the weather be like tomorrow?"
    ]


def test_every_expected_section_holds_the_fact_and_may_be_read(session: Session):
    add_policies(session)
    policies = {policy.code: policy for policy in session.scalars(select(Policy))}

    for question in QUESTIONS:
        actor = Actor(uuid4(), uuid4(), "Someone", "someone@example.com", question.asked_by)
        for answer in question.answers:
            policy = policies[answer.policy]
            [section] = [s for s in policy.sections if s.number == answer.section]
            assert answer.fact in " ".join(section.text.split()), question.text
            record = Record("policy", readers=policy.readers)
            assert decide(actor, Action.POLICY_READ, record) is Decision.ALLOWED, question.text
