from collections.abc import Generator, Sequence
from contextlib import closing
from datetime import UTC, datetime
from textwrap import shorten
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.agent.engine import AssistantEngine, Failed, Part, Source, Text, TicketOffer
from app.ai.ports import Message
from app.errors import invalid, not_found
from app.models import (
    AnswerStatus,
    AuditResult,
    Chat,
    ChatMessage,
    MessageSource,
    Speaker,
    TicketCategory,
)
from app.services import audit
from app.services.permissions import Action, Actor, Record, authorize
from app.services.policies import can_open

TITLE_LENGTH = 60
REMEMBERED = 12  # Messages. Enough for a follow-up, and a long chat doesn't cost more each time


class ChatService:
    """Everything here is done as `actor`. Nobody else can open their chats, not even HR."""

    def __init__(self, session: Session, actor: Actor) -> None:
        self._session = session
        self._actor = actor

    def create(self) -> Chat:
        self._authorize_own()
        chat = Chat(employee_id=self._actor.employee_id)
        self._session.add(chat)
        self._session.commit()
        return chat

    def list_own(self) -> Sequence[Chat]:
        """The latest first, without the ones where nothing was asked."""
        self._authorize_own()
        return self._session.scalars(
            select(Chat)
            .where(Chat.employee_id == self._actor.employee_id, Chat.title.is_not(None))
            .order_by(Chat.updated_at.desc())
        ).all()

    def get(self, chat_id: UUID) -> Chat:
        return self._authorized_chat(Action.CHAT_USE, chat_id)

    def may_still_read(self, message: ChatMessage) -> bool:
        """No, when one of its policies was retired or isn't for this person any more."""
        return all(can_open(self._actor, source.policy) for source in message.sources)

    def earlier_messages(self, chat_id: UUID) -> list[Message]:
        """What was said before the newest message, oldest first, for the assistant to read.

        An answer from a policy that this person may no longer read is left out, so it can't come
        back in new words. No transaction is open afterwards.
        """
        self._authorize_own()
        newest_first = self._session.scalars(
            select(ChatMessage)
            .join(Chat, ChatMessage.chat_id == Chat.id)
            .where(Chat.id == chat_id, Chat.employee_id == self._actor.employee_id)
            .order_by(ChatMessage.created_at.desc())
            .limit(REMEMBERED + 1)
        ).all()
        earlier = [
            Message(message.role.value, message.text)
            for message in reversed(newest_first[1:])  # The newest is being answered now
            if message.text and self.may_still_read(message)
        ]
        self._session.commit()
        return earlier

    def delete(self, chat_id: UUID) -> None:
        chat = self._authorized_chat(Action.CHAT_DELETE, chat_id)
        self._session.delete(chat)
        audit.add(
            self._session,
            Action.CHAT_DELETE,
            AuditResult.ALLOWED,
            actor_id=self._actor.employee_id,
            record_type="chat",
            record_id=chat_id,
        )
        self._session.commit()

    def answer(self, chat_id: UUID, text: str, engine: AssistantEngine) -> Generator[Part]:
        """Checks and saves the question now. The answer is saved when the parts have ended."""
        chat = self._authorized_chat(Action.CHAT_USE, chat_id)
        text = text.strip()
        if not text:
            raise invalid({"text": "Write a message first."})
        chat.title = chat.title or _title_from(text)
        chat.updated_at = datetime.now(UTC)
        self._session.add(ChatMessage(chat_id=chat_id, role=Speaker.USER, text=text))
        self._session.commit()  # Nothing stays open in the database while we wait for the model.
        return self._saving(chat_id, engine.run(chat_id, text))

    def _saving(self, chat_id: UUID, parts: Generator[Part]) -> Generator[Part]:
        """Passes the parts on, then saves the text, its sources and how the answer ended."""
        text = ""
        sources: list[Source] = []
        offer: TicketCategory | None = None
        status = AnswerStatus.STOPPED  # Unless it gets to an end of its own
        try:
            with closing(parts):
                for part in parts:
                    if isinstance(part, Text):
                        text += part.text
                    if isinstance(part, Source):
                        sources.append(part)
                    if isinstance(part, TicketOffer):
                        offer = part.category
                    if isinstance(part, Failed):
                        status = AnswerStatus.FAILED  # Now, because nobody asks for more after it
                    yield part
            if status is not AnswerStatus.FAILED:
                status = AnswerStatus.DONE
        except Exception:
            status = AnswerStatus.FAILED
            raise
        finally:
            self._save_answer(chat_id, text, sources, offer, status)

    def _save_answer(
        self,
        chat_id: UUID,
        text: str,
        sources: Sequence[Source],
        offer: TicketCategory | None,
        status: AnswerStatus,
    ) -> None:
        if self._session.get(Chat, chat_id) is None:
            return  # Deleted in another tab while the answer was being written
        self._session.add(
            ChatMessage(
                chat_id=chat_id,
                role=Speaker.ASSISTANT,
                text=text,
                status=status,
                ticket_offer=offer,
                sources=[
                    MessageSource(
                        id=source.id,
                        marker=source.marker,
                        policy_id=source.policy_id,
                        number=source.number,
                        heading=source.heading,
                        page=source.page,
                    )
                    for source in sources
                ],
            )
        )
        self._session.commit()

    def _authorize_own(self) -> None:
        own = Record("chat", owner_id=self._actor.employee_id)
        authorize(self._session, self._actor, Action.CHAT_USE, own)

    def _authorized_chat(self, action: Action, chat_id: UUID) -> Chat:
        chat = self._session.get(Chat, chat_id)
        # Asked even when nothing has this ID, so a wrong guess looks the same and is audited too.
        owner_id = chat.employee_id if chat else None
        authorize(self._session, self._actor, action, Record("chat", id=chat_id, owner_id=owner_id))
        if chat is None:
            raise not_found()
        return chat


def _title_from(question: str) -> str:
    title = shorten(question, TITLE_LENGTH, placeholder="…")
    return title if title != "…" else question[: TITLE_LENGTH - 1] + "…"  # One very long word
