from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import Field

from app.models import Ticket, TicketCategory, TicketStatus
from app.routes.dependencies import CurrentActor, Database, Input, Output, PersonOut
from app.services.tickets import TicketService

router = APIRouter(prefix="/api/tickets", tags=["Support tickets"])


class NewTicket(Input):
    category: TicketCategory
    summary: str = Field(max_length=1000)


class TicketAnswer(Input):
    status: TicketStatus | None = None
    reply: str | None = Field(default=None, max_length=1000)


class TicketOut(Output):
    id: UUID
    reference: str
    requester: PersonOut
    category: TicketCategory
    summary: str
    status: TicketStatus
    reply: str | None
    created_at: datetime


class TicketList(Output):
    items: list[TicketOut]
    next_cursor: str | None = None


def ticket_service(session: Database, actor: CurrentActor) -> TicketService:
    return TicketService(session, actor)


Tickets = Annotated[TicketService, Depends(ticket_service)]


def _out(ticket: Ticket) -> TicketOut:
    return TicketOut(
        id=ticket.id,
        reference=ticket.reference,
        requester=PersonOut.model_validate(ticket.employee),
        category=ticket.category,
        summary=ticket.summary,
        status=ticket.status,
        reply=ticket.reply,
        created_at=ticket.created_at,
    )


@router.post("", status_code=201)
def post_ticket(new: NewTicket, tickets: Tickets) -> TicketOut:
    return _out(tickets.create(new.category, new.summary))


@router.get("")
def get_tickets(tickets: Tickets) -> TicketList:
    return TicketList(items=[_out(ticket) for ticket in tickets.list_all()])


@router.get("/{ticket_id}")
def get_ticket(ticket_id: UUID, tickets: Tickets) -> TicketOut:
    return _out(tickets.get(ticket_id))


@router.patch("/{ticket_id}")
def patch_ticket(ticket_id: UUID, answer: TicketAnswer, tickets: Tickets) -> TicketOut:
    return _out(tickets.update(ticket_id, answer.status, answer.reply))
