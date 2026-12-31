import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.errors import AppError, invalid, not_found
from app.models import (
    AuditResult,
    Policy,
    PolicyCategory,
    PolicySection,
    PolicyStatus,
    Readers,
)
from app.services import audit
from app.services.permissions import Action, Actor, Decision, Record, authorize, decide
from app.services.policy_text import read_pages, share_found, words_in

GOOD_MATCH = 0.5  # At least half of the words
MAX_RESULTS = 10
MAX_PDF_BYTES = 10 * 1024 * 1024


@dataclass(frozen=True)
class PolicyHit:
    policy: Policy
    page: int
    score: float


def pages_of(pdf: bytes) -> list[PolicySection]:
    """One section for each page. Step 6 splits by heading instead."""
    return [
        PolicySection(position=number, heading=f"Page {number}", text=text)
        for number, text in enumerate(read_pages(pdf), start=1)
    ]


class PolicyService:
    """Everything here is done as `actor`. No method takes the current user."""

    def __init__(self, session: Session, actor: Actor) -> None:
        self._session = session
        self._actor = actor

    # Reading

    def list_all(self) -> Sequence[Policy]:
        """Published policies the actor may read. Whoever can change readers sees that all exist."""
        authorize(self._session, self._actor, Action.POLICY_READ)
        policies = select(Policy)
        if not self._can_change_readers():
            policies = policies.where(
                Policy.status == PolicyStatus.PUBLISHED, Policy.readers.in_(self._my_readers())
            )
        return self._session.scalars(policies.order_by(Policy.title, Policy.version)).all()

    def get(self, policy_id: UUID) -> Policy:
        """The details. Whoever can change the readers sees these without being one of them."""
        changes = self._can_change_readers()
        action = Action.POLICY_CHANGE_READERS if changes else Action.POLICY_READ
        return self._authorized_policy(action, policy_id)

    def get_with_pdf(self, policy_id: UUID) -> Policy:
        """Only for its readers."""
        return self._authorized_policy(Action.POLICY_READ, policy_id)

    def can_open(self, policy: Policy) -> bool:
        record = Record("policy", readers=_open_to(policy))
        return decide(self._actor, Action.POLICY_READ, record) is Decision.ALLOWED

    def _can_change_readers(self) -> bool:
        return decide(self._actor, Action.POLICY_CHANGE_READERS) is Decision.ALLOWED

    def search(self, words: str) -> list[PolicyHit]:
        """The pages with most of these words, best first. Only current text, even for HR."""
        authorize(self._session, self._actor, Action.POLICY_READ)
        # Filtered here, before anything is compared, so a hidden policy can't leave a trace.
        sections = self._session.scalars(
            select(PolicySection)
            .join(PolicySection.policy)
            .where(Policy.status == PolicyStatus.PUBLISHED, Policy.readers.in_(self._my_readers()))
            .options(joinedload(PolicySection.policy))
            .order_by(Policy.title, PolicySection.position)
        )
        wanted = words_in(words)
        hits = [PolicyHit(s.policy, s.position, share_found(wanted, s.text)) for s in sections]
        good = [hit for hit in hits if hit.score >= GOOD_MATCH]
        return sorted(good, key=lambda hit: hit.score, reverse=True)[:MAX_RESULTS]

    def _my_readers(self) -> list[Readers]:
        """Which kinds of policy the actor may read, answered by the one permission function."""
        return [
            readers
            for readers in Readers
            if decide(self._actor, Action.POLICY_READ, Record("policy", readers=readers))
            is Decision.ALLOWED
        ]

    # Managing

    def create(
        self,
        title: str,
        category: PolicyCategory,
        version: str,
        effective_date: date,
        readers: Readers,
        file_name: str,
        pdf: bytes,
    ) -> Policy:
        """Saves a draft. Nobody outside HR sees it until it is published."""
        authorize(self._session, self._actor, Action.POLICY_MANAGE)
        title, version = title.strip(), version.strip()
        empty = {"title": title, "version": version}
        if problems := {field: "Fill this in." for field, value in empty.items() if not value}:
            raise invalid(problems)
        if len(pdf) > MAX_PDF_BYTES:
            raise invalid({"pdf": "Choose a PDF of at most 10 MB."})
        try:
            pages = pages_of(pdf)
        except ValueError as error:
            raise invalid({"pdf": str(error)}) from error
        same = select(Policy.id).where(Policy.title == title, Policy.version == version)
        if self._session.scalar(same):
            message = f"{title} already has a version {version}."
            raise AppError(409, "policy_exists", message, {"version": message})
        policy = Policy(
            title=title,
            category=category,
            version=version,
            effective_date=effective_date,
            readers=readers,
            status=PolicyStatus.DRAFT,
            file_name=re.split(r"[/\\]", file_name)[-1][-200:],
            pdf=pdf,
            sections=pages,
        )
        self._session.add(policy)
        self._session.flush()
        self._audit(policy, "policy.create")
        self._session.commit()
        return policy

    def publish(self, policy_id: UUID) -> Policy:
        """Makes it readable, and retires the version it replaces in the same step."""
        policy = self._authorized_policy(Action.POLICY_MANAGE, policy_id)
        self._move(policy, {PolicyStatus.DRAFT}, PolicyStatus.PUBLISHED)
        older = select(Policy).where(
            Policy.title == policy.title,
            Policy.status == PolicyStatus.PUBLISHED,
            Policy.id != policy.id,
        )
        for replaced in self._session.scalars(older).all():
            replaced.status = PolicyStatus.RETIRED
            self._audit(replaced, "policy.retire", f"replaced by version {policy.version}")
        self._audit(policy, "policy.publish", f"for {policy.readers}")
        self._session.commit()
        return policy

    def retire(self, policy_id: UUID) -> Policy:
        """Nobody but HR sees it any more. It is kept, and can't come back."""
        policy = self._authorized_policy(Action.POLICY_MANAGE, policy_id)
        self._move(policy, {PolicyStatus.DRAFT, PolicyStatus.PUBLISHED}, PolicyStatus.RETIRED)
        self._audit(policy, "policy.retire")
        self._session.commit()
        return policy

    def change_readers(self, policy_id: UUID, readers: Readers) -> Policy:
        """Works at once, because every list, search and PDF asks the database."""
        policy = self._authorized_policy(Action.POLICY_CHANGE_READERS, policy_id)
        if policy.status is PolicyStatus.RETIRED:
            message = "This policy is retired, so its readers can't change."
            raise AppError(409, "invalid_status_change", message)
        if readers is not policy.readers:
            change = f"from {policy.readers} to {readers}"
            policy.readers = readers
            self._audit(policy, "policy.change_readers", change)
            self._session.commit()
        return policy

    def _move(self, policy: Policy, allowed_from: set[PolicyStatus], to: PolicyStatus) -> None:
        if policy.status not in allowed_from:
            message = "This policy has already moved on. Reload the page to see it."
            raise AppError(409, "invalid_status_change", message)
        policy.status = to

    def _authorized_policy(self, action: Action, policy_id: UUID) -> Policy:
        policy = self._session.get(Policy, policy_id)
        # Asked even when nothing has this ID, so a wrong guess looks the same and is audited too.
        readers = _open_to(policy) if policy else None
        authorize(
            self._session, self._actor, action, Record("policy", id=policy_id, readers=readers)
        )
        if policy is None:
            raise not_found()
        return policy

    def _audit(self, policy: Policy, action: str, reason: str | None = None) -> None:
        audit.add(
            self._session,
            action,
            AuditResult.ALLOWED,
            actor_id=self._actor.employee_id,
            record_type="policy",
            record_id=policy.id,
            reason=reason,
        )


def _open_to(policy: Policy) -> Readers | None:
    """None is for a role that reads everything, so drafts and retired policies stay with HR."""
    return policy.readers if policy.status is PolicyStatus.PUBLISHED else None
