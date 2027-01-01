from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from pydantic import Field, JsonValue

from app.ai.agent.engine import AssistantEngine, Source
from app.ai.agent.stream import saved_parts, stream_response
from app.models import AnswerStatus, Chat, ChatMessage, MessageSource, Speaker
from app.routes.dependencies import CurrentActor, Database, Input, Output
from app.services.chats import ChatService

router = APIRouter(prefix="/api/chats", tags=["Chats"])


class NewMessage(Input):
    """Only the new message. The server knows the earlier ones, so nobody can invent them."""

    text: str = Field(max_length=4000)


class MessageMetadata(Output):
    status: AnswerStatus | Literal["unavailable"] | None


class MessageOut(Output):
    """In the shape that the browser builds from the stream."""

    id: UUID
    role: Speaker
    parts: list[dict[str, JsonValue]]
    metadata: MessageMetadata


class ChatSummary(Output):
    id: UUID
    title: str | None
    updated_at: datetime


class ChatList(Output):
    items: list[ChatSummary]
    next_cursor: str | None = None


class ChatOut(ChatSummary):
    messages: list[MessageOut]


def chat_service(session: Database, actor: CurrentActor) -> ChatService:
    return ChatService(session, actor)


def assistant_engine(request: Request, session: Database, actor: CurrentActor) -> AssistantEngine:
    return request.app.state.new_engine(session, actor)


Chats = Annotated[ChatService, Depends(chat_service)]
Engine = Annotated[AssistantEngine, Depends(assistant_engine)]


def _source(source: MessageSource) -> Source:
    policy = source.policy
    return Source(
        id=source.id,
        marker=source.marker,
        policy_id=policy.id,
        title=policy.title,
        code=policy.code,
        version=policy.version,
        number=source.number,
        heading=source.heading,
        page=source.page,
    )


def _message_out(message: ChatMessage, readable: bool) -> MessageOut:
    sources = [_source(source) for source in message.sources]
    return MessageOut(
        id=message.id,
        role=message.role,
        parts=saved_parts(message.text, sources, message.ticket_offer) if readable else [],
        metadata=MessageMetadata(status=message.status if readable else "unavailable"),
    )


def _chat_out(chat: Chat, chats: ChatService) -> ChatOut:
    return ChatOut(
        id=chat.id,
        title=chat.title,
        updated_at=chat.updated_at,
        messages=[_message_out(m, chats.may_still_read(m)) for m in chat.messages],
    )


@router.post("", status_code=201)
def post_chat(chats: Chats) -> ChatSummary:
    return ChatSummary.model_validate(chats.create())


@router.get("")
def get_chats(chats: Chats) -> ChatList:
    return ChatList(items=[ChatSummary.model_validate(chat) for chat in chats.list_own()])


@router.get("/{chat_id}")
def get_chat(chat_id: UUID, chats: Chats) -> ChatOut:
    return _chat_out(chats.get(chat_id), chats)


@router.delete("/{chat_id}", status_code=204)
def delete_chat(chat_id: UUID, chats: Chats) -> None:
    chats.delete(chat_id)


@router.post("/{chat_id}/messages")
def post_message(
    chat_id: UUID, message: NewMessage, chats: Chats, engine: Engine
) -> StreamingResponse:
    return stream_response(chats.answer(chat_id, message.text, engine))
