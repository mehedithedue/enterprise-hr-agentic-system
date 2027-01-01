"""Starts, times and ends one step, so that every step is measured in the same way."""

from collections.abc import Generator, Sequence
from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime
from time import monotonic
from typing import Any
from uuid import UUID, uuid4

from app.ai.agent.answering import AnsweringModel, WrittenBy
from app.ai.agent.engine import Failed, Part, Problem, Step, Writing
from app.ai.ports import Message


class OpenStep:
    def __init__(self, facts: Any) -> None:
        self.running = Step(uuid4(), facts, "running", datetime.now(UTC))
        self._began = monotonic()

    def done(self, source_ids: Sequence[UUID] = (), **facts: object) -> Step:
        """`facts` are the ones that are known now. The step keeps the others."""
        return replace(
            self.running,
            status="done",
            facts=replace(self.running.facts, **facts),
            duration_ms=self._passed(),
            source_ids=tuple(source_ids),
        )

    def failed(self, problem: Problem, **facts: object) -> Step:
        return replace(
            self.running,
            status="failed",
            facts=replace(self.running.facts, **facts),
            duration_ms=self._passed(),
            problem=problem,
        )

    def _passed(self) -> int:
        return round((monotonic() - self._began) * 1000)


def short_name(model: str | None) -> str | None:
    """Without the provider in front, which says nothing to the person."""
    return model and model.split(":", 1)[-1]


def written(model: AnsweringModel, messages: Sequence[Message]) -> Generator[Part]:
    """An answer that is shown as the model writes it, as one step."""
    step = OpenStep(Writing())
    yield step.running
    name = None
    with closing(model.write(messages)) as parts:
        for part in parts:
            if isinstance(part, WrittenBy):
                name = short_name(part.model)
                continue
            if isinstance(part, Failed):
                yield step.failed(Problem("unavailable"), model=name)
                yield part
                return
            yield part
    yield step.done(model=name, answered=True)
