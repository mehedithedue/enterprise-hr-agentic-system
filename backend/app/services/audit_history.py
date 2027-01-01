from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import AuditRecord
from app.services.permissions import MATRIX, Action, Actor, Scope, authorize

NEWEST = 200
ACCOUNT_EVENTS = AuditRecord.record_type == "account"


class AuditHistoryService:
    """Reads the audit history. There is no way to change it, here or anywhere else."""

    def __init__(self, session: Session, actor: Actor) -> None:
        self._session = session
        self._actor = actor

    def list_newest(self) -> Sequence[AuditRecord]:
        """HR events or account events, depending on the role."""
        authorize(self._session, self._actor, Action.AUDIT_READ)
        scopes = MATRIX[Action.AUDIT_READ][self._actor.role]
        mine = ACCOUNT_EVENTS if Scope.ACCOUNT_EVENTS in scopes else ~ACCOUNT_EVENTS
        return self._session.scalars(
            select(AuditRecord)
            .options(joinedload(AuditRecord.actor))
            .where(mine)
            .order_by(AuditRecord.at.desc())
            .limit(NEWEST)
        ).all()
