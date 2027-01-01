"""Turns an engine's parts into the stream that the chat screen reads. See docs/API.md.

The format is the AI SDK's UI message stream. Only this file knows it.
"""

import json
import logging
from collections.abc import Generator, Sequence
from contextlib import closing
from dataclasses import asdict
from traceback import extract_tb
from typing import Any

from anyio import CancelScope
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic_core import to_jsonable_python
from starlette.types import Receive, Scope, Send

from app.ai.agent.answering import SORRY
from app.ai.agent.engine import (
    ActionCancelled,
    ActionSaved,
    ConfirmCard,
    Failed,
    Part,
    Source,
    Step,
    Text,
    TicketOffer,
)
from app.models import TicketCategory

log = logging.getLogger(__name__)

type Line = dict[str, Any]


class _Response(StreamingResponse):
    """Tells the engine when the person presses Stop or leaves. Python alone would do it some time
    later, and then the engine couldn't save the answer as stopped.
    """

    def __init__(self, events: Generator[str]) -> None:
        super().__init__(
            events,
            media_type="text/event-stream",
            headers={"x-vercel-ai-ui-message-stream": "v1"},
        )
        self._events = events

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            # Shielded, because the request may be cancelled already. In a thread, because the
            # engine may save something.
            with CancelScope(shield=True):
                await run_in_threadpool(self._events.close)


def stream_response(parts: Generator[Part]) -> StreamingResponse:
    return _Response(_to_events(parts))


def _to_events(parts: Generator[Part]) -> Generator[str]:
    for line in _framed(parts):
        yield f"data: {json.dumps(to_jsonable_python(line))}\n\n"
    yield "data: [DONE]\n\n"


def saved_parts(
    text: str, sources: Sequence[Source], ticket_offer: TicketCategory | None = None
) -> list[Line]:
    """The parts of a saved message, as the browser would have built them from the stream."""
    lines = [line for source in sources for line in _lines_of(source)]
    if text:
        lines.append({"type": "text", "text": text})
    if ticket_offer:
        lines += _lines_of(TicketOffer(ticket_offer))
    return to_jsonable_python(lines)


def _framed(parts: Generator[Part]) -> Generator[Line]:
    """Adds the start, the end and the borders around text, so that no engine has to."""
    yield {"type": "start"}
    blocks = 0
    in_text = False
    failure = ""
    with closing(parts):
        try:
            for part in parts:
                if in_text and not isinstance(part, Text):
                    yield {"type": "text-end", "id": f"text-{blocks}"}
                    in_text = False
                if isinstance(part, Failed):
                    failure = part.text
                    break
                if isinstance(part, Text):
                    if not in_text:
                        blocks += 1
                        in_text = True
                        yield {"type": "text-start", "id": f"text-{blocks}"}
                    yield {"type": "text-delta", "id": f"text-{blocks}", "delta": part.text}
                else:
                    yield from _lines_of(part)
        except Exception as error:
            # Never the error's own text: it can hold a salary or what the person asked.
            places = ", ".join(f"{p.filename}:{p.lineno}" for p in extract_tb(error.__traceback__))
            log.error("The engine failed: %s at %s", type(error).__name__, places)
            failure = SORRY
    if in_text:
        yield {"type": "text-end", "id": f"text-{blocks}"}
    yield {"type": "error", "errorText": failure} if failure else {"type": "finish"}


def _lines_of(
    part: Step | Source | TicketOffer | ConfirmCard | ActionSaved | ActionCancelled,
) -> list[Line]:
    match part:
        case Step():
            problem = asdict(part.problem) if part.problem else {}
            data = {
                "tool": part.facts.tool,
                "status": part.status,
                "started_at": part.started_at,
                "duration_ms": part.duration_ms,
                "changes_data": part.changes_data,
                "facts": asdict(part.facts) | problem,
                "source_ids": part.source_ids,
            }
            return [{"type": "data-step", "id": part.id, "data": data}]
        case Source():
            # The browser's library drops any other field of ours.
            ours = {k: v for k, v in asdict(part).items() if k not in ("id", "title")}
            return [
                {
                    "type": "source-document",
                    "sourceId": part.id,
                    "mediaType": "application/pdf",
                    "title": part.title,
                    "providerMetadata": {"hr": ours},
                }
            ]
        case TicketOffer():
            return [{"type": "data-ticket-offer", "data": {"category": part.category}}]
        case ConfirmCard():
            return [
                {
                    "type": "tool-input-available",
                    "toolCallId": part.action_id,
                    "toolName": part.tool,
                    "input": part.details,
                },
                {
                    "type": "tool-approval-request",
                    "toolCallId": part.action_id,
                    "approvalId": part.action_id,
                    "approvalDescriptor": {"expires_at": part.expires_at},
                },
            ]
        case ActionSaved():
            return [
                {
                    "type": "tool-output-available",
                    "toolCallId": part.action_id,
                    "output": part.saved,
                }
            ]
        case ActionCancelled():
            return [{"type": "tool-output-denied", "toolCallId": part.action_id}]
