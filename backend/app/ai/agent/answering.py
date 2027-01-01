"""Uses a language model, also on a bad day: the main one, then the backup, then a polite end."""

import logging
from collections.abc import Generator, Sequence
from contextlib import closing
from dataclasses import dataclass

from pydantic import BaseModel

from app.ai.agent.engine import Failed, Text
from app.ai.ports import AIError, LanguageModel, Message

log = logging.getLogger(__name__)

SORRY = (
    "I can't answer right now. Please try again in a few minutes. "
    "If it can't wait, ask HR on the Support page."
)
CUT_SHORT = "The answer was cut short. Please ask again."


@dataclass(frozen=True)
class WrittenBy:
    """The model that answers. It comes just before the first piece, once it is certain."""

    model: str


class AnsweringModel:
    def __init__(self, main: LanguageModel, backup: LanguageModel | None = None) -> None:
        self._main = main
        self._backup = backup

    def write(self, messages: Sequence[Message]) -> Generator[WrittenBy | Text | Failed]:
        """Yields the name of the model that answers, then the answer in pieces.

        The backup only takes over before the first piece. Later it would start another answer
        below half of this one.
        """
        for model in self._in_order():
            started = False
            try:
                with closing(model.write(messages)) as pieces:
                    for piece in pieces:
                        if not started:
                            started = True
                            yield WrittenBy(model.name)
                        yield Text(piece)
                return
            except AIError:  # The adapter has logged why
                if started:
                    yield Failed(CUT_SHORT)
                    return
        yield Failed(SORRY)

    def fill_in[T: BaseModel](self, instructions: str, text: str, form: type[T]) -> tuple[T, str]:
        """The form, and the name of the model that filled it in. Raises AIError when none can."""
        for model in self._in_order():
            try:
                return model.fill_in(instructions, text, form), model.name
            except AIError:
                continue
        raise AIError("No model could fill in the form")

    def _in_order(self) -> Generator[LanguageModel]:
        yield self._main
        if self._backup:
            log.warning("Going on with the backup, %s", self._backup.name)
            yield self._backup
