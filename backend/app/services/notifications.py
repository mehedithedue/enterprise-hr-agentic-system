from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import not_found
from app.models import Notification
from app.services.permissions import Action, Actor, Record, authorize


def add(session: Session, employee_id: UUID, text: str) -> None:
    """The caller commits, so a change and its notification are saved together or not at all."""
    session.add(Notification(employee_id=employee_id, text=text))


class NotificationService:
    """Everything here is done as `actor`. No method takes the current user."""

    def __init__(self, session: Session, actor: Actor) -> None:
        self._session = session
        self._actor = actor

    def list_own(self) -> Sequence[Notification]:
        """Newest first."""
        me = self._actor.employee_id
        own = Record("notification", owner_id=me)
        authorize(self._session, self._actor, Action.NOTIFICATION_READ, own)
        return self._session.scalars(
            select(Notification)
            .where(Notification.employee_id == me)
            .order_by(Notification.created_at.desc())
            .limit(100)
        ).all()

    def mark_read(self, notification_id: UUID) -> None:
        notification = self._session.get(Notification, notification_id)
        owner_id = notification.employee_id if notification else None
        record = Record("notification", id=notification_id, owner_id=owner_id)
        authorize(self._session, self._actor, Action.NOTIFICATION_READ, record)
        if notification is None:
            raise not_found()
        notification.read = True
        self._session.commit()
