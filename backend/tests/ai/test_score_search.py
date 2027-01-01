"""Scoring policy search, with a fake embedder and a fake judge."""

import pytest
from sqlalchemy.orm import Session

from app.ai.evals.judge import Judge, Opinion
from app.ai.evals.policy_questions import Answer, PolicyQuestion
from app.ai.evals.score_search import NOTHING, Result, score, summary
from app.ai.rag.embedding.index import PolicyIndex
from app.ai.rag.embedding.reindex import make_searchable
from app.ai.rag.retrieval.hybrid_search import SearchMode
from app.models import Role
from app.seeders.policies import add_policies
from tests.fakes import FakeEmbedder, FakeModel

GOOD = Opinion(reason="It is there.", relevance=2, correctness=2)
NOTES = PolicyQuestion(
    "HR-LEAVE-003 medical notes", Role.EMPLOYEE, (Answer("HR-LEAVE-003", "4", "No note is needed"),)
)
HIDDEN = PolicyQuestion("HR-INT-001", Role.EMPLOYEE)


def run(
    session: Session, index: PolicyIndex, questions: list[PolicyQuestion], model: FakeModel
) -> list[Result]:
    add_policies(session)
    make_searchable(session, index)
    return score(session, index, SearchMode.HYBRID, questions, Judge(model))


def test_the_right_section_first_passes_both_ways(session: Session, index: PolicyIndex):
    model = FakeModel(GOOD)

    [result] = run(session, index, [NOTES], model)

    assert result.found[0] == "HR-LEAVE-003 section 4"
    assert (result.first, result.in_results) == (True, True)
    assert result.verdict and result.verdict.passed
    sent = model.asked[0][1]
    assert "No note is needed for absences" in sent  # The judge reads the text, not only the name


def test_a_wrong_expected_section_is_a_miss(session: Session, index: PolicyIndex):
    elsewhere = PolicyQuestion(NOTES.text, Role.EMPLOYEE, (Answer("HR-CON-001", "1", "x"),))

    [result] = run(session, index, [elsewhere], FakeModel(GOOD))

    assert (result.first, result.in_results) == (False, False)


def test_finding_nothing_is_right_when_there_is_no_answer(session: Session, index: PolicyIndex):
    model = FakeModel(GOOD)

    [hidden, found] = run(
        session, index, [HIDDEN, PolicyQuestion("sick leave", Role.EMPLOYEE)], model
    )

    assert (hidden.found, hidden.in_results) == ([], True)
    assert any(json_text for _, json_text in model.asked if NOTHING in json_text)
    assert found.found and not found.in_results


def test_a_judge_that_fails_once_does_not_stop_the_run(session: Session, index: PolicyIndex):
    model = FakeModel(GOOD, fails_on="medical notes")

    [broken, fine] = run(session, index, [NOTES, HIDDEN], model)

    assert broken.verdict is None and broken.in_results
    assert fine.verdict is not None
    counts = summary([broken, fine])
    assert (counts["judged"], counts["judge_passed"], counts["judge_failed_to_answer"]) == (1, 1, 1)


def test_it_stops_when_search_by_meaning_is_down(
    session: Session, index: PolicyIndex, embedder: FakeEmbedder
):
    """Otherwise a run without the model would look like a bad score of the model."""
    add_policies(session)
    make_searchable(session, index)
    embedder.broken = True

    with pytest.raises(SystemExit):
        score(session, index, SearchMode.HYBRID, [NOTES], Judge(FakeModel(GOOD)))
