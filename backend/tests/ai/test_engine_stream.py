"""A fake engine plays an answer, and the browser gets the stream that docs/API.md describes."""

import contextlib
import json
import logging
from datetime import UTC, datetime
from uuid import UUID, uuid4

import anyio
import pytest
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient
from starlette.requests import ClientDisconnect

from app.ai.agent.answering import SORRY
from app.ai.agent.engine import (
    ActionCancelled,
    ActionSaved,
    AssistantEngine,
    BalanceLookup,
    ConfirmCard,
    Failed,
    PayrollLookup,
    PolicySearch,
    Problem,
    Source,
    Step,
    Text,
    TicketOffer,
)
from app.ai.agent.stream import stream_response
from app.ai.rag.retrieval.hybrid_search import SearchMode
from app.models import TicketCategory
from tests.fakes import FakeEngine

CHAT = uuid4()
STEP, SOURCE, POLICY, ACTION = (UUID(int=n) for n in range(1, 5))
NOW = datetime(2027, 1, 4, 14, 5, tzinfo=UTC)


def get(engine: AssistantEngine, answer_card: bool = False):
    """Asks the engine through a real route."""
    app = FastAPI()

    @app.get("/")
    def route() -> StreamingResponse:
        if answer_card:
            return stream_response(engine.resume(CHAT, ACTION, "confirm"))
        return stream_response(engine.run(CHAT, "Can I carry over leave?"))

    return TestClient(app).get("/")


def parts_of(body: str) -> list[dict]:
    *lines, done, end = body.split("\n\n")
    assert (done, end) == ("data: [DONE]", "")
    return [json.loads(line.removeprefix("data: ")) for line in lines]


def types_of(parts: list[dict]) -> list[str]:
    return [part["type"] for part in parts]


def test_the_browser_is_told_which_format_it_gets():
    response = get(FakeEngine(Text("Yes.")))

    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.headers["x-vercel-ai-ui-message-stream"] == "v1"


def test_pieces_of_text_become_one_block():
    parts = parts_of(get(FakeEngine(Text("Yes, "), Text("up to 5\n\ndays."))).text)

    assert parts == [
        {"type": "start"},
        {"type": "text-start", "id": "text-1"},
        {"type": "text-delta", "id": "text-1", "delta": "Yes, "},
        {"type": "text-delta", "id": "text-1", "delta": "up to 5\n\ndays."},
        {"type": "text-end", "id": "text-1"},
        {"type": "finish"},
    ]


def test_a_step_is_sent_again_in_full_when_it_ends():
    running = Step(STEP, PolicySearch(SearchMode.HYBRID), "running", NOW)
    done = Step(
        STEP,
        PolicySearch(SearchMode.HYBRID, 4, embedding_model="model"),
        "done",
        NOW,
        duration_ms=812,
        source_ids=(SOURCE,),
    )

    _, first, second, _ = parts_of(get(FakeEngine(running, done)).text)

    assert first == {
        "type": "data-step",
        "id": str(STEP),
        "data": {
            "tool": "search_policies",
            "status": "running",
            "started_at": "2027-01-04T14:05:00Z",
            "duration_ms": None,
            "changes_data": False,
            "facts": {
                "mode": "hybrid",
                "sections_found": None,
                "limited": False,
                "embedding_model": None,
            },
            "source_ids": [],
        },
    }
    assert second["id"] == first["id"]
    assert second["data"] == first["data"] | {
        "status": "done",
        "duration_ms": 812,
        "facts": {
            "mode": "hybrid",
            "sections_found": 4,
            "limited": False,
            "embedding_model": "model",
        },
        "source_ids": [str(SOURCE)],
    }


def test_a_failed_step_says_why_and_what_came_next():
    problem = Problem("timed_out", "went_on_without")
    step = Step(STEP, BalanceLookup(2027), "failed", NOW, 20_000, problem=problem)

    _, sent, _ = parts_of(get(FakeEngine(step)).text)

    assert sent["data"]["facts"] == {
        "year": 2027,
        "problem": "timed_out",
        "then": "went_on_without",
    }


def test_a_payroll_step_has_no_place_for_an_amount():
    _, sent, _ = parts_of(get(FakeEngine(Step(STEP, PayrollLookup("2026-12"), "done", NOW))).text)

    assert sent["data"]["facts"] == {"period": "2026-12"}
    with pytest.raises(TypeError):
        PayrollLookup("2026-12", net_cents=472000)  # type: ignore[call-arg]


def test_a_source_keeps_our_fields_where_the_screen_can_read_them():
    source = Source(SOURCE, 1, POLICY, "Annual Leave", "HR-LEAVE-001", "1.0", "4", "Carry-Over", 2)

    _, sent, _ = parts_of(get(FakeEngine(source)).text)

    assert sent == {
        "type": "source-document",
        "sourceId": str(SOURCE),
        "mediaType": "application/pdf",
        "title": "Annual Leave",
        "providerMetadata": {
            "hr": {
                "marker": 1,
                "policy_id": str(POLICY),
                "code": "HR-LEAVE-001",
                "version": "1.0",
                "number": "4",
                "heading": "Carry-Over",
                "page": 2,
            }
        },
    }


def test_an_offer_of_a_ticket_is_a_field_and_not_a_sentence():
    parts = parts_of(get(FakeEngine(Text("Sorry."), TicketOffer(TicketCategory.POLICY))).text)

    assert parts[-2] == {"type": "data-ticket-offer", "data": {"category": "policy"}}


def test_text_around_a_step_becomes_two_blocks():
    step = Step(STEP, BalanceLookup(2027), "done", NOW, 5)

    parts = parts_of(get(FakeEngine(Text("Let me look."), step, Text("17 days."))).text)

    block = ["text-start", "text-delta", "text-end"]
    assert types_of(parts) == ["start", *block, "data-step", *block, "finish"]
    assert (parts[1]["id"], parts[5]["id"]) == ("text-1", "text-2")


def test_a_confirm_card_waits_for_an_answer():
    card = ConfirmCard(ACTION, "request_leave", {"start_date": "2027-02-01"}, NOW)

    _, details, question, _ = parts_of(get(FakeEngine(card)).text)

    assert details == {
        "type": "tool-input-available",
        "toolCallId": str(ACTION),
        "toolName": "request_leave",
        "input": {"start_date": "2027-02-01"},
    }
    assert question == {
        "type": "tool-approval-request",
        "toolCallId": str(ACTION),
        "approvalId": str(ACTION),
        "approvalDescriptor": {"expires_at": "2027-01-04T14:05:00Z"},
    }


@pytest.mark.parametrize(
    ("part", "sent"),
    [
        (
            ActionSaved(ACTION, {"status": "pending_approval"}),
            {"type": "tool-output-available", "output": {"status": "pending_approval"}},
        ),
        (ActionCancelled(ACTION), {"type": "tool-output-denied"}),
    ],
)
def test_the_answer_to_a_card_is_sent_as_fields(part, sent: dict):
    engine = FakeEngine(part)

    parts = parts_of(get(engine, answer_card=True).text)

    assert engine.asked == [(CHAT, ACTION, "confirm")]
    assert parts[1] == sent | {"toolCallId": str(ACTION)}


def test_a_failed_answer_keeps_its_text_and_ends_with_the_reason():
    parts = parts_of(get(FakeEngine(Text("You have"), Failed(SORRY), Text("never"))).text)

    assert types_of(parts) == ["start", "text-start", "text-delta", "text-end", "error"]
    assert parts[-1]["errorText"] == SORRY


def test_a_bug_in_an_engine_shows_and_logs_no_details(caplog: pytest.LogCaptureFixture):
    with caplog.at_level(logging.ERROR):
        response = get(FakeEngine(Text("You have"), ValueError("net pay is 4720.00")))

    parts = parts_of(response.text)
    assert types_of(parts) == ["start", "text-start", "text-delta", "text-end", "error"]
    assert parts[-1]["errorText"] == SORRY
    assert "ValueError" in caplog.text
    assert "fakes.py" in caplog.text  # Where it happened, to find the bug
    assert "4720" not in response.text + caplog.text


@pytest.mark.parametrize("server", ["2.3", "2.4"])
def test_stop_ends_the_engine(server: str):
    """Servers report a closed connection in two ways: as a message, or when sending fails."""
    engine = FakeEngine(Text("One."), Text("Two."), Text("Three."))
    response = stream_response(engine.run(CHAT, "Hello"))

    async def connection() -> None:
        gone = anyio.Event()

        async def receive() -> dict:
            await gone.wait()
            return {"type": "http.disconnect"}

        async def send(message: dict) -> None:
            if b"One." in message.get("body", b""):
                gone.set()
                if server == "2.4":
                    raise OSError
                await anyio.sleep_forever()  # Until the response is cancelled

        scope = {"type": "http", "asgi": {"spec_version": server}}
        with contextlib.suppress(ClientDisconnect):
            await response(scope, receive, send)
        # Checked here, before Python tidies up by itself.
        assert engine.ended

    anyio.run(connection)
    assert engine.played == 1
