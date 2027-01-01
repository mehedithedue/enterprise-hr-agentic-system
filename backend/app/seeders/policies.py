"""The made-up company's policies, from the PDFs in policies/."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.rag.chunking.pdf_sections import printed_code
from app.models import Policy, PolicyCategory, PolicyStatus, Readers
from app.services.policies import sections_of
from app.settings import BACKEND

POLICIES = BACKEND.parent / "policies"

LEAVE = PolicyCategory.LEAVE
ATTENDANCE = PolicyCategory.ATTENDANCE
CONDUCT = PolicyCategory.CONDUCT
OTHER = PolicyCategory.OTHER
BENEFITS = PolicyCategory.BENEFITS
ONBOARDING = PolicyCategory.ONBOARDING

EVERYONE = Readers.EVERYONE
MANAGERS = Readers.MANAGERS
HR = Readers.HR

# File, title, category, and who can read it at first. After that, only the database counts.
FILES: list[tuple[str, str, PolicyCategory, Readers]] = [
    ("annual-leave.pdf", "Annual Leave and Vacation Policy", LEAVE, EVERYONE),
    ("sick-leave.pdf", "Sick Leave Policy", LEAVE, EVERYONE),
    ("leaves-of-absence.pdf", "Leaves of Absence Policy", LEAVE, EVERYONE),
    ("working-hours.pdf", "Working Hours and Attendance Policy", ATTENDANCE, EVERYONE),
    ("remote-work.pdf", "Remote and Hybrid Work Policy", ATTENDANCE, EVERYONE),
    (
        "disconnecting-and-monitoring.pdf",
        "Disconnecting From Work and Electronic Monitoring Policy",
        ATTENDANCE,
        EVERYONE,
    ),
    ("employee-benefits.pdf", "Employee Benefits Policy", BENEFITS, EVERYONE),
    ("code-of-conduct.pdf", "Code of Conduct", CONDUCT, EVERYONE),
    (
        "harassment-prevention.pdf",
        "Harassment, Bullying and Violence Prevention Policy",
        CONDUCT,
        EVERYONE,
    ),
    (
        "information-security.pdf",
        "Information Security and Acceptable Use Policy",
        CONDUCT,
        EVERYONE,
    ),
    ("dress-code-and-phones.pdf", "Dress Code and Personal Phone Use Policy", CONDUCT, EVERYONE),
    ("equal-opportunity.pdf", "Equal Opportunity and Accommodation Policy", CONDUCT, EVERYONE),
    ("onboarding.pdf", "Onboarding and Probation Policy", ONBOARDING, EVERYONE),
    ("health-and-safety.pdf", "Workplace Health and Safety Policy", OTHER, EVERYONE),
    ("performance-reviews.pdf", "Performance Review and Development Policy", OTHER, EVERYONE),
    ("leaving-the-company.pdf", "Leaving the Company Policy", OTHER, EVERYONE),
    ("team-leave-planning.pdf", "Team Leave Planning and Coverage Policy", LEAVE, MANAGERS),
    ("performance-concerns.pdf", "Managing Performance Concerns Guide", CONDUCT, MANAGERS),
    ("termination-and-layoffs.pdf", "Termination and Temporary Layoff Procedure", OTHER, MANAGERS),
    ("workplace-investigations.pdf", "Workplace Investigation Procedure", CONDUCT, HR),
]


def add_policies(session: Session) -> int:
    """Adds and publishes the ones that are missing. A policy HR changed or retired stays so."""
    known = set(session.scalars(select(Policy.title)))
    missing = [make_policy(*details) for details in FILES if details[1] not in known]
    session.add_all(missing)
    session.commit()
    return len(missing)


def make_policy(file_name: str, title: str, category: PolicyCategory, readers: Readers) -> Policy:
    pdf = (POLICIES / file_name).read_bytes()
    sections = sections_of(pdf)
    return Policy(
        title=title,
        code=printed_code(sections[0].text),
        category=category,
        version="1.0",
        effective_date=date(2027, 1, 1),
        readers=readers,
        status=PolicyStatus.PUBLISHED,
        file_name=file_name,
        pdf=pdf,
        sections=sections,
    )


def split_policies(session: Session) -> None:
    """Splits the PDF of every policy that has no sections."""
    for policy in session.scalars(select(Policy).where(~Policy.sections.any())):
        policy.sections = sections_of(policy.pdf)
        policy.code = printed_code(policy.sections[0].text)
    session.commit()
