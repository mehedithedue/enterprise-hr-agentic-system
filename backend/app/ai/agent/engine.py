"""What every engine does, whether it is plain Python or LangGraph. See docs/adr/0001.

An engine yields parts in our own words. `stream.py` turns them into what the browser reads, so two
engines can't send it in two ways.
"""

from collections.abc import Generator, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import ClassVar, Literal, Protocol
from uuid import UUID

from app.ai.rag.retrieval.hybrid_search import SearchMode
from app.models import TicketCategory

# What a step may show, for each tool. Only these fields exist, so a salary, a raw argument or an
# error can't slip in. None means not known yet. The list is also in docs/API.md.


@dataclass(frozen=True)
class Understanding:
    """A model read the message and chose a service."""

    tool: ClassVar = "understand_request"
    model: str | None = None
    service: str | None = None


@dataclass(frozen=True)
class Writing:
    """A model wrote the answer."""

    tool: ClassVar = "write_answer"
    model: str | None = None
    answered: bool | None = None  # False when what was found doesn't answer the question


@dataclass(frozen=True)
class PolicySearch:
    tool: ClassVar = "search_policies"
    mode: SearchMode
    sections_found: int | None = None
    limited: bool = False
    embedding_model: str | None = None  # None when search by meaning wasn't used


@dataclass(frozen=True)
class ProfileLookup:
    tool: ClassVar = "get_profile"


@dataclass(frozen=True)
class BalanceLookup:
    tool: ClassVar = "get_leave_balance"
    year: int


@dataclass(frozen=True)
class PayrollLookup:
    tool: ClassVar = "get_payroll_summary"
    period: str | None = None  # Such as "2026-12"


@dataclass(frozen=True)
class Problem:
    """Why a step failed, and what the assistant did next."""

    problem: Literal["unavailable", "timed_out"]
    # None when the answer ended there
    then: Literal["tried_again", "used_backup", "went_on_without"] | None = None


@dataclass(frozen=True)
class Text:
    """The next piece of the answer."""

    text: str


@dataclass(frozen=True)
class Step:
    """One thing the assistant did. Yield it again with the same ID to update it."""

    id: UUID
    facts: Understanding | Writing | PolicySearch | ProfileLookup | BalanceLookup | PayrollLookup
    status: Literal["running", "done", "failed", "stopped"]
    started_at: datetime
    duration_ms: int | None = None
    changes_data: bool = False
    source_ids: tuple[UUID, ...] = ()
    problem: Problem | None = None


@dataclass(frozen=True)
class Source:
    """A policy section that the model got to answer from. Yield it before the text, so that an
    answer that is stopped halfway still has its sources.
    """

    id: UUID
    marker: int  # The answer points to it with this number, such as [1]
    policy_id: UUID
    title: str
    code: str | None
    version: str
    number: str | None
    heading: str
    page: int


@dataclass(frozen=True)
class TicketOffer:
    """The assistant isn't sure, so the screen offers to ask HR. This creates nothing."""

    category: TicketCategory


@dataclass(frozen=True)
class ConfirmCard:
    """Nothing is saved until the person presses Confirm. Then `resume` goes on."""

    action_id: UUID
    tool: str
    details: Mapping[str, str | int | None]
    expires_at: datetime


@dataclass(frozen=True)
class ActionSaved:
    """What the database holds after Confirm, as fields."""

    action_id: UUID
    saved: Mapping[str, str | int | None]


@dataclass(frozen=True)
class ActionCancelled:
    action_id: UUID


@dataclass(frozen=True)
class Failed:
    """No answer. The text is for the person, so it holds no details. Nothing comes after it."""

    text: str


type Part = (
    Text | Step | Source | TicketOffer | ConfirmCard | ActionSaved | ActionCancelled | Failed
)


class AssistantEngine(Protocol):
    """Made for one signed-in person, like a service, so no method asks who that is.

    Both methods are generators. Closing one early means the person pressed Stop or left.
    """

    def run(self, chat_id: UUID, text: str) -> Generator[Part]:
        """Answers a new message. The engine loads the earlier ones itself."""
        ...

    def resume(
        self, chat_id: UUID, action_id: UUID, answer: Literal["confirm", "cancel"]
    ) -> Generator[Part]:
        """Goes on after the person answered a Confirm card."""
        ...
