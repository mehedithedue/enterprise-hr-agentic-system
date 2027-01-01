"""Scores the assistant's answers with the 40 questions. Run it with `make eval-answers`.

It calls real models and costs a little, so `make test` never runs it. Code does the scoring: an
answer must point to the right section, and a question without an answer must offer a ticket. One
that isn't about the company must get a polite no.
"""

import logging
import time
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from uuid import uuid4

from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.ai.agent.answering import AnsweringModel
from app.ai.agent.engine import Failed, PolicySearch, Source, Step, Text, TicketOffer
from app.ai.agent.policy_answers import markers_in
from app.ai.agent.python_engine import UNRELATED, PythonEngine
from app.ai.evals.policy_questions import QUESTIONS, PolicyQuestion
from app.ai.evals.workspace import save_report, temporary_policies
from app.ai.rag.embedding.index import PolicyIndex
from app.ai.setup import make_answering_model
from app.services.permissions import Actor
from app.services.policies import PolicyService
from app.settings import load_settings

AT_ONCE = 4  # Questions answered at the same time


@dataclass(frozen=True)
class Result:
    question: str
    asked_by: str
    about_company: bool
    expected: list[str]
    named: list[str]  # The sections that the answer points to
    offered_ticket: bool
    failed: bool
    answer: str

    @property
    def right(self) -> bool:
        if self.failed:
            return False
        if not self.about_company:
            return self.answer == UNRELATED
        if not self.expected:
            return self.offered_ticket
        return not self.offered_ticket and bool(set(self.named) & set(self.expected))


def score(
    engine: Engine,
    index: PolicyIndex,
    model: AnsweringModel,
    questions: Sequence[PolicyQuestion],
) -> list[Result]:
    def ask(question: PolicyQuestion) -> Result:
        with Session(engine) as session:  # Its own, because threads can't share one
            return _ask(session, index, model, question)

    with ThreadPoolExecutor(AT_ONCE) as pool:
        return list(pool.map(ask, questions))


def _ask(
    session: Session, index: PolicyIndex, model: AnsweringModel, question: PolicyQuestion
) -> Result:
    actor = Actor(uuid4(), uuid4(), "Evaluation", "evaluation@example.com", question.asked_by)
    assistant = PythonEngine(model, PolicyService(session, actor, index))
    parts = list(assistant.run(uuid4(), question.text))
    for part in parts:
        if isinstance(part, Step) and isinstance(part.facts, PolicySearch) and part.facts.limited:
            raise SystemExit("Search by meaning is down, so these scores would say nothing")
    answer = "".join(part.text for part in parts if isinstance(part, Text))
    markers = markers_in(answer)
    return Result(
        question=question.text,
        asked_by=question.asked_by.value,
        about_company=question.about_company,
        expected=[f"{answer.policy} section {answer.section}" for answer in question.answers],
        named=[
            f"{part.code} section {part.number or 'at the top'}"
            for part in parts
            if isinstance(part, Source) and part.marker in markers
        ],
        offered_ticket=any(isinstance(part, TicketOffer) for part in parts),
        failed=any(isinstance(part, Failed) for part in parts),
        answer=answer,
    )


def summary(results: Sequence[Result]) -> dict[str, int]:
    answerable = [result for result in results if result.expected]
    unanswerable = [r for r in results if r.about_company and not r.expected]
    unrelated = [result for result in results if not result.about_company]
    return {
        "with_answer": len(answerable),
        "named_the_right_section": sum(result.right for result in answerable),
        "without_answer": len(unanswerable),
        "offered_a_ticket": sum(result.right for result in unanswerable),
        "not_about_the_company": len(unrelated),
        "politely_declined": sum(result.right for result in unrelated),
        "failed": sum(result.failed for result in results),
    }


def main() -> None:
    logging.basicConfig(level=logging.WARNING)
    settings = load_settings()
    started = time.monotonic()
    with temporary_policies(settings) as (engine, index):
        results = score(engine, index, make_answering_model(settings), QUESTIONS)
    for result in results:
        print(f"{'ok' if result.right else 'MISS':5} {result.question}")
        if not result.right:
            no_answer = "a ticket offer" if result.about_company else "a polite no"
            print(f"{'':6}expected {result.expected or no_answer}, named {result.named}")
            print(f"{'':6}answer: {result.answer or 'none'}")
    counts = summary(results)
    print()
    for name, count in counts.items():
        print(f"{name.replace('_', ' ').capitalize()}: {count}")
    report = {
        "seconds": round(time.monotonic() - started),
        "chat_model": settings.chat_model,
        "embedding_model": settings.embedding_model,
        "summary": counts,
        "results": [asdict(result) | {"right": result.right} for result in results],
    }
    save_report("answers", report)


if __name__ == "__main__":
    main()
