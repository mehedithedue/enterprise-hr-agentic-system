"""Every table. Importing this package registers them all, which migrations rely on."""

from app.models.audit import AuditRecord, AuditResult
from app.models.leave import Holiday, LeaveAllowance, LeaveRequest, LeaveStatus, LeaveType
from app.models.notifications import Notification
from app.models.payroll import PayrollSummary
from app.models.people import Account, Department, Employee, Role, SignInSession
from app.models.policies import (
    Policy,
    PolicyCategory,
    PolicySection,
    PolicyStatus,
    Readers,
)
from app.models.tickets import Ticket, TicketCategory, TicketStatus

__all__ = [
    "Account",
    "AuditRecord",
    "AuditResult",
    "Department",
    "Employee",
    "Holiday",
    "LeaveAllowance",
    "LeaveRequest",
    "LeaveStatus",
    "LeaveType",
    "Notification",
    "PayrollSummary",
    "Policy",
    "PolicyCategory",
    "PolicySection",
    "PolicyStatus",
    "Readers",
    "Role",
    "SignInSession",
    "Ticket",
    "TicketCategory",
    "TicketStatus",
]
