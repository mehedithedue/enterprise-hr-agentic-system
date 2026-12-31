from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, joinedload

from app import clock
from app.errors import invalid, not_found
from app.models import AuditResult, Ticket, TicketCategory, TicketStatus
from app.services import audit
from app.services.permissions import Action, Actor, Decision, Record, authorize, decide


class TicketService:
    """Everything here is done as `actor`. No method takes the current user."""

    def __init__(self, session: Session, actor: Actor) -> None:
        self._session = session
        self._actor = actor

    def create(self, category: TicketCategory, summary: str) -> Ticket:
        me = self._actor.employee_id
        own = Record("ticket", owner_id=me)
        authorize(self._session, self._actor, Action.TICKET_CREATE, own)
        summary = summary.strip()
        if not summary:
            raise invalid({"summary": "Say what you need help with."})
        ticket = Ticket(
            reference=self._next_reference(),
            employee_id=me,
            category=category,
            summary=summary,
            status=TicketStatus.OPEN,
        )
        self._session.add(ticket)
        self._session.flush()
        self._audit(ticket, Action.TICKET_CREATE)
        self._session.commit()
        return ticket

    def list_all(self) -> Sequence[Ticket]:
        """Every ticket the actor may read, newest first: their own, or everyone's for HR."""
        me = self._actor.employee_id
        own = Record("ticket", owner_id=me)
        authorize(self._session, self._actor, Action.TICKET_READ, own)
        tickets = select(Ticket).options(joinedload(Ticket.employee))
        # Nobody's ticket: only a role that may read all of them is allowed.
        if decide(self._actor, Action.TICKET_READ, Record("ticket")) is not Decision.ALLOWED:
            tickets = tickets.where(Ticket.employee_id == me)
        return self._session.scalars(tickets.order_by(Ticket.created_at.desc())).all()

    def get(self, ticket_id: UUID) -> Ticket:
        return self._authorized_ticket(Action.TICKET_READ, ticket_id)

    def update(
        self, ticket_id: UUID, status: TicketStatus | None = None, reply: str | None = None
    ) -> Ticket:
        """Changes only what is given."""
        ticket = self._authorized_ticket(Action.TICKET_UPDATE, ticket_id)
        new: dict[str, object] = {}
        if status is not None:
            new["status"] = status
        if reply is not None:
            new["reply"] = reply.strip() or None
        changed = [field for field, value in new.items() if getattr(ticket, field) != value]
        for field in changed:
            setattr(ticket, field, new[field])
        if changed:
            # Only the names: the history can't be deleted, so what people wrote stays out of it.
            self._audit(ticket, Action.TICKET_UPDATE, reason=", ".join(changed))
        self._session.commit()
        return ticket

    def _next_reference(self) -> str:
        this_year = f"HR-{clock.today().year}-"
        same_year = Ticket.reference.startswith(this_year)
        # A write, so another new ticket waits for our commit and can't count the same number.
        self._session.execute(update(Ticket).where(same_year).values(reference=Ticket.reference))
        # Tickets are never deleted, so counting them gives the next number.
        count = self._session.scalar(select(func.count()).select_from(Ticket).where(same_year))
        return f"{this_year}{(count or 0) + 1:04}"

    def _authorized_ticket(self, action: Action, ticket_id: UUID) -> Ticket:
        ticket = self._session.get(Ticket, ticket_id)
        # Asked even when nothing has this ID, so a wrong guess looks the same and is audited too.
        owner_id = ticket.employee_id if ticket else None
        record = Record("ticket", id=ticket_id, owner_id=owner_id)
        authorize(self._session, self._actor, action, record)
        if ticket is None:
            raise not_found()
        return ticket

    def _audit(self, ticket: Ticket, action: Action, reason: str | None = None) -> None:
        audit.add(
            self._session,
            action,
            AuditResult.ALLOWED,
            actor_id=self._actor.employee_id,
            record_type="ticket",
            record_id=ticket.id,
            reason=reason,
        )
