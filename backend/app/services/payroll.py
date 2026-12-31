from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import not_found
from app.models import PayrollSummary
from app.services.permissions import Action, Actor, Record, authorize


class PayrollService:
    """Reads the actor's own payroll. There is no method to change it or to name someone else."""

    def __init__(self, session: Session, actor: Actor) -> None:
        self._session = session
        self._actor = actor

    def get_own_summary(self, period: str | None = None) -> PayrollSummary:
        """Without a period, the latest one."""
        me = self._actor.employee_id
        authorize(self._session, self._actor, Action.PAYROLL_READ, Record("payroll", owner_id=me))
        summaries = select(PayrollSummary).where(PayrollSummary.employee_id == me)
        if period:
            summaries = summaries.where(PayrollSummary.period == period)
        summary = self._session.scalars(summaries.order_by(PayrollSummary.period.desc())).first()
        if summary is None:
            raise not_found()
        return summary
