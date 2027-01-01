"""Scores policy search with the 40 questions. Run it with `make eval`.

It calls real models and costs a little, so `make test` never runs it. It builds its own database
and vectors each time. So every run starts the same, and your own data is neither used nor changed.
"""

import json
import logging
import time
from argparse import ArgumentParser
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from sqlalchemy.orm import Session

from app.ai.evals.judge import Judge, Verdict
from app.ai.evals.policy_questions import QUESTIONS, PolicyQuestion
from app.ai.ports import AIError
from app.ai.rag.embedding.index import PolicyIndex
from app.ai.rag.embedding.reindex import make_searchable
from app.ai.rag.retrieval.hybrid_search import SearchMode
from app.ai.setup import make_judge, make_temporary_policy_index
from app.database import make_engine, migrate
from app.seeders.policies import add_policies
from app.services.permissions import Actor
from app.services.policies import PolicyHit, PolicyService
from app.settings import BACKEND, load_settings

REPORTS = BACKEND / "eval-reports"
AT_ONCE = 8  # Questions sent to the judge at the same time
NOTHING = "Nothing was found."


@dataclass(frozen=True)
class Result:
    question: str
    asked_by: str
    expected: list[str]
    found: list[str]  # Best first
    first: bool  # Code: the best result is right
    in_results: bool  # Code: a right section is in the results, or rightly nothing
    verdict: Verdict | None  # The judge, or None when it failed to answer


@dataclass(frozen=True)
class Found:
    name: str
    text: str


def score(
    session: Session,
    index: PolicyIndex,
    mode: SearchMode,
    questions: Sequence[PolicyQuestion],
    judge: Judge,
) -> list[Result]:
    # All searches come first, because a database session can't be shared between threads.
    found = [_search(session, index, mode, question) for question in questions]

    def verdict_on(question: PolicyQuestion, sections: list[Found]) -> Verdict | None:
        actual = "\n\n".join(section.text for section in sections) or NOTHING
        try:
            return judge.judge(question.text, _reference(question), actual)
        except AIError:
            return None  # Already logged. One failure mustn't lose the other answers.

    with ThreadPoolExecutor(AT_ONCE) as pool:
        verdicts = list(pool.map(verdict_on, questions, found))
    return [
        _result(question, [section.name for section in sections], verdict)
        for question, sections, verdict in zip(questions, found, verdicts, strict=True)
    ]


def _search(
    session: Session, index: PolicyIndex, mode: SearchMode, question: PolicyQuestion
) -> list[Found]:
    actor = Actor(uuid4(), uuid4(), "Evaluation", "evaluation@example.com", question.asked_by)
    result = PolicyService(session, actor, index).search(question.text, mode)
    if result.limited:
        raise SystemExit("Search by meaning is down, so these scores would say nothing about it")
    return [_found(hit) for hit in result.hits]


def _found(hit: PolicyHit) -> Found:
    section = hit.section
    name = f"{hit.policy.code} section {section.number or 'at the top'}"
    return Found(name, f"{name}: {section.heading}\n{section.text}")


def _reference(question: PolicyQuestion) -> str:
    if not question.answers:
        return "No policy that this person may read answers this question."
    return "Any one of these is enough: " + " / ".join(answer.fact for answer in question.answers)


def _result(question: PolicyQuestion, found: list[str], verdict: Verdict | None) -> Result:
    expected = [f"{answer.policy} section {answer.section}" for answer in question.answers]
    return Result(
        question=question.text,
        asked_by=question.asked_by.value,
        expected=expected,
        found=found,
        first=found[0] in expected if found else not expected,
        in_results=bool(set(found) & set(expected)) if expected else not found,
        verdict=verdict,
    )


def summary(results: Sequence[Result]) -> dict[str, int]:
    answerable = [result for result in results if result.expected]
    unanswerable = [result for result in results if not result.expected]
    verdicts = [result.verdict for result in results if result.verdict]
    return {
        "with_answer": len(answerable),
        "right_section_first": sum(result.first for result in answerable),
        "right_section_in_top_5": sum(result.in_results for result in answerable),
        "without_answer": len(unanswerable),
        "rightly_found_nothing": sum(result.in_results for result in unanswerable),
        "judged": len(verdicts),
        "judge_passed": sum(verdict.passed for verdict in verdicts),
        "judge_failed_to_answer": len(results) - len(verdicts),
        "average_score": round(sum(v.score for v in verdicts) / len(verdicts)) if verdicts else 0,
    }


def _as_json(result: Result) -> dict[str, object]:
    verdict = result.verdict
    totals = {"score": verdict.score, "passed": verdict.passed} if verdict else {}
    return asdict(result) | {"verdict": asdict(verdict) | totals if verdict else None}


def _print(results: Sequence[Result], counts: dict[str, int]) -> None:
    print("\nCode  Judge  Question")
    for result in results:
        code = "ok" if result.in_results else "MISS"
        judge = str(result.verdict.score) if result.verdict else "ERROR"
        print(f"{code:5} {judge:6} {result.question}")
        if not result.in_results or not (result.verdict and result.verdict.passed):
            print(
                f"{'':13}expected {result.expected or 'nothing'}, found {result.found or 'nothing'}"
            )
            print(f"{'':13}judge: {result.verdict.reason if result.verdict else 'no answer'}")
    print()
    for name, count in counts.items():
        print(f"{name.replace('_', ' ').capitalize()}: {count}")


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--mode", type=SearchMode, choices=list(SearchMode), default="hybrid")
    mode = parser.parse_args().mode
    logging.basicConfig(level=logging.WARNING)
    settings = load_settings()
    judge = make_judge(settings)
    started = time.monotonic()
    with TemporaryDirectory() as folder:
        url = f"sqlite:///{Path(folder) / 'eval.db'}"
        migrate(url)
        engine = make_engine(url)
        with Session(engine) as session:
            add_policies(session)
            index = make_temporary_policy_index(settings)
            make_searchable(session, index)
            results = score(session, index, mode, QUESTIONS, judge)
        engine.dispose()
    counts = summary(results)
    _print(results, counts)
    now = datetime.now(UTC)
    report = {
        "at": now.isoformat(timespec="seconds"),
        "seconds": round(time.monotonic() - started),
        "mode": mode.value,
        "embedding_model": settings.embedding_model,
        "judge_model": judge.name,
        "summary": counts,
        "results": [_as_json(result) for result in results],
    }
    REPORTS.mkdir(exist_ok=True)
    file = REPORTS / f"search-{mode.value}-{now:%Y%m%d-%H%M%S}.json"
    file.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(f"\nSaved {file.relative_to(BACKEND.parent)}")


if __name__ == "__main__":
    main()
