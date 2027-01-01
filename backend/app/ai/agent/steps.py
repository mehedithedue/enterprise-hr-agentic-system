"""Starts, times and ends one step, so that every step is measured in the same way."""

from collections.abc import Generator, Sequence
from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime
from time import monotonic
from typing import Any
from uuid import UUID, uuid4

from app.ai.agent.answering import AnsweringModel, WrittenBy
from app.ai.agent.engine import Failed, Part, Problem, Step, Text, Writing
from app.ai.ports import Message

NO_ANSWER = "NO_ANSWER"  # What a model writes when its evidence doesn't answer the question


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


def written(
    model: AnsweringModel, messages: Sequence[Message]
) -> Generator[Part, None, str | None]:
    """An answer that is shown as the model writes it, as one step.

    Returns the whole text. It is empty when the model wrote NO_ANSWER, which is never shown, and
    None when the answer failed and nothing may come after it.
    """
    text = ""
    held = ""  # Kept back while it can still turn out to be the code word
    gave_up = False
    name = None
    step = OpenStep(Writing())
    yield step.running
    with closing(model.write(messages)) as parts:
        for part in parts:
            if isinstance(part, WrittenBy):
                name = short_name(part.model)
                continue
            if isinstance(part, Failed):
                if held:
                    yield Text(held)
                yield step.failed(Problem("unavailable"), model=name)
                yield part
                return None
            text += part.text
            held += part.text
            start = text.lstrip()
            if start.startswith(NO_ANSWER):
                gave_up = True
                break
            if not NO_ANSWER.startswith(start):
                yield Text(held)
                held = ""
    if gave_up or not text.strip():
        yield step.done(model=name, answered=False)
        return ""
    if held:
        yield Text(held)
    yield step.done(model=name, answered=True)
    return text
