"""Gets an answer from a language model, also on a bad day."""

import logging
from collections.abc import Sequence

from app.ai.ports import AIError, ChatModel, Message, Reply

log = logging.getLogger(__name__)

SORRY = (
    "I can't answer right now. Please try again in a few minutes. "
    "If it can't wait, ask HR on the Support page."
)


class AnsweringModel:
    """The main model, then the backup, then a polite reply. So it never raises AIError."""

    def __init__(self, main: ChatModel, backup: ChatModel | None = None) -> None:
        self._models = [main, backup] if backup else [main]

    def reply(self, messages: Sequence[Message]) -> Reply:
        """`model` in the reply says who answered. It is None for the polite one."""
        for place, model in enumerate(self._models):
            if place > 0:
                log.warning("Answering with the backup, %s", model.name)
            try:
                return model.reply(messages)
            except AIError:
                continue  # The adapter has logged why
        return Reply(SORRY, None)
