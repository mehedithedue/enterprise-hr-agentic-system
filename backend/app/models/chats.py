from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, HasId, UtcDateTime, one_of


class Speaker(StrEnum):
    """The names that language models and the browser's library use too."""

    USER = "user"
    ASSISTANT = "assistant"


class AnswerStatus(StrEnum):
    DONE = "done"
    FAILED = "failed"
    STOPPED = "stopped"


class Chat(HasId, Base):
    """One person's conversation with the assistant. Only they can open it."""

    __tablename__ = "chats"

    employee_id: Mapped[UUID] = mapped_column(ForeignKey("employees.id"), index=True)
    title: Mapped[str | None] = mapped_column(String(60))  # None until something is asked
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=lambda: datetime.now(UTC))
    updated_at: Mapped[datetime] = mapped_column(UtcDateTime, default=lambda: datetime.now(UTC))

    messages: Mapped[list["ChatMessage"]] = relationship(
        order_by="ChatMessage.created_at", cascade="all, delete-orphan"
    )


class ChatMessage(HasId, Base):
    __tablename__ = "chat_messages"

    chat_id: Mapped[UUID] = mapped_column(ForeignKey("chats.id"), index=True)
    role: Mapped[Speaker] = mapped_column(one_of(Speaker, "role"))
    text: Mapped[str] = mapped_column(Text)
    # How an answer ended. None for a question.
    status: Mapped[AnswerStatus | None] = mapped_column(one_of(AnswerStatus, "status"))
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=lambda: datetime.now(UTC))
