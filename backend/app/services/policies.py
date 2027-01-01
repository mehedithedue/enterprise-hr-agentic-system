import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from sqlalchemy import ColumnElement, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.ai.rag.chunking.chunks import chunks_of
from app.ai.rag.chunking.pdf_sections import printed_code, split_pdf
from app.ai.rag.embedding.index import PolicyIndex
from app.ai.rag.retrieval.hybrid_search import Candidate, Merged, SearchMode, hybrid_search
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

MAX_RESULTS = 5
MAX_PDF_BYTES = 10 * 1024 * 1024


@dataclass(frozen=True)
class PolicyHit:
    section: PolicySection
    score: float
    found_by: tuple[str, ...]  # The searches that found it

    @property
    def policy(self) -> Policy:
        return self.section.policy


@dataclass(frozen=True)
class PolicySearch:
    hits: list[PolicyHit]
    limited: bool = False  # Search by meaning was down, so something may be missing
    embedding_model: str | None = None  # None when search by meaning wasn't used


@dataclass(frozen=True)
class SectionText:
    """One section as plain values, so nothing has to come from the database while a model reads."""

    policy_id: UUID
    title: str
    code: str | None
    version: str
    number: str | None
    heading: str
    page: int
    text: str


@dataclass(frozen=True)
class Evidence:
    sections: list[SectionText]
    limited: bool
    embedding_model: str | None


def can_open(actor: Actor, policy: Policy) -> bool:
    record = Record("policy", readers=_open_to(policy))
    return decide(actor, Action.POLICY_READ, record) is Decision.ALLOWED


def sections_of(pdf: bytes) -> list[PolicySection]:
    return [
        PolicySection(
            position=position, number=s.number, heading=s.heading, page=s.page, text=s.text
        )
        for position, s in enumerate(split_pdf(pdf), start=1)
    ]


class PolicyService:
    """Everything here is done as `actor`. No method takes the current user."""

    def __init__(self, session: Session, actor: Actor, index: PolicyIndex) -> None:
        self._session = session
        self._actor = actor
        self._index = index

    # Reading

    def list_all(self) -> Sequence[Policy]:
        """Published policies the actor may read. Whoever can change readers sees that all exist."""
        authorize(self._session, self._actor, Action.POLICY_READ)
        policies = select(Policy)
        if not self._can_change_readers():
            policies = policies.where(*self._may_find())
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
        return can_open(self._actor, policy)

    def _can_change_readers(self) -> bool:
        return decide(self._actor, Action.POLICY_CHANGE_READERS) is Decision.ALLOWED

    def search(self, question: str, mode: SearchMode = SearchMode.HYBRID) -> PolicySearch:
        """The sections that fit the question, best first. Only current text, even for HR."""
        authorize(self._session, self._actor, Action.POLICY_READ)
        if not question.strip():
            return PolicySearch([])
        candidates = self._candidates()
        self._session.commit()  # Nothing stays open in the database while we wait for the model.
        found = hybrid_search(question, candidates, self._index, mode, MAX_RESULTS)
        hits = self._still_allowed(found.hits)
        return PolicySearch(hits, found.limited, found.embedding_model)

    def find_evidence(self, question: str) -> Evidence:
        """The same search, for the assistant. No transaction is open afterwards."""
        found = self.search(question)
        sections = [
            SectionText(
                policy_id=hit.policy.id,
                title=hit.policy.title,
                code=hit.policy.code,
                version=hit.policy.version,
                number=hit.section.number,
                heading=hit.section.heading,
                page=hit.section.page,
                text=hit.section.text,
            )
            for hit in found.hits
        ]
        self._session.commit()
        return Evidence(sections, found.limited, found.embedding_model)

    def _candidates(self) -> list[Candidate]:
        policies = self._session.scalars(
            select(Policy)
            .where(*self._may_find())
            .options(selectinload(Policy.sections))
            .order_by(Policy.title)
        )
        return [
            Candidate(
                section_id=section.id,
                policy_id=policy.id,
                title=policy.title,
                code=policy.code,
                category=policy.category.value,
                number=section.number,
                heading=section.heading,
                text=section.text,
            )
            for policy in policies
            for section in policy.sections
        ]

    def _still_allowed(self, found: Sequence[Merged]) -> list[PolicyHit]:
        """Asked again, because a policy may have been retired or made private meanwhile."""
        allowed = self._session.scalars(
            select(PolicySection)
            .join(PolicySection.policy)
            .where(
                PolicySection.id.in_([hit.candidate.section_id for hit in found]),
                *self._may_find(),
            )
            .options(joinedload(PolicySection.policy))
        )
        sections = {section.id: section for section in allowed}
        return [
            PolicyHit(sections[hit.candidate.section_id], hit.score, hit.found_by)
            for hit in found
            if hit.candidate.section_id in sections
        ]

    def _may_find(self) -> tuple[ColumnElement[bool], ColumnElement[bool]]:
        """Filters before anything is compared, so a hidden policy can't leave a trace."""
        return Policy.status == PolicyStatus.PUBLISHED, Policy.readers.in_(self._my_readers())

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
            sections = sections_of(pdf)
        except ValueError as error:
            raise invalid({"pdf": str(error)}) from error
        same = select(Policy.id).where(Policy.title == title, Policy.version == version)
        if self._session.scalar(same):
            message = f"{title} already has a version {version}."
            raise AppError(409, "policy_exists", message, {"version": message})
        policy = Policy(
            title=title,
            code=printed_code(sections[0].text),
            category=category,
            version=version,
            effective_date=effective_date,
            readers=readers,
            status=PolicyStatus.DRAFT,
            file_name=re.split(r"[/\\]", file_name)[-1][-200:],
            pdf=pdf,
            sections=sections,
        )
        self._session.add(policy)
        self._session.flush()
        self._audit(policy, "policy.create")
        self._session.commit()
        return policy

    def publish(self, policy_id: UUID) -> Policy:
        """Makes it readable and searchable, and retires the version it replaces, all at once."""
        policy = self._authorized_policy(Action.POLICY_MANAGE, policy_id)
        self._check_status(policy, {PolicyStatus.DRAFT})
        chunks = chunks_of(policy)
        self._session.commit()  # Nothing stays open in the database while we wait for the model.
        self._index.add(chunks)
        # Checked again, because someone else may have published or retired it meanwhile.
        self._move(policy, {PolicyStatus.DRAFT}, PolicyStatus.PUBLISHED)
        older = select(Policy).where(
            Policy.title == policy.title,
            Policy.status == PolicyStatus.PUBLISHED,
            Policy.id != policy.id,
        )
        replaced_policies = self._session.scalars(older).all()
        for replaced in replaced_policies:
            replaced.status = PolicyStatus.RETIRED
            self._audit(replaced, "policy.retire", f"replaced by version {policy.version}")
        self._audit(policy, "policy.publish", f"for {policy.readers}")
        old_ids = [replaced.id for replaced in replaced_policies]
        self._session.commit()
        for old_id in old_ids:
            self._index.remove(old_id)
        return policy

    def retire(self, policy_id: UUID) -> Policy:
        """Nobody but HR sees it any more. It is kept, and can't come back."""
        policy = self._authorized_policy(Action.POLICY_MANAGE, policy_id)
        self._move(policy, {PolicyStatus.DRAFT, PolicyStatus.PUBLISHED}, PolicyStatus.RETIRED)
        self._audit(policy, "policy.retire")
        self._session.commit()
        self._index.remove(policy_id)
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
        self._check_status(policy, allowed_from)
        policy.status = to

    def _check_status(self, policy: Policy, allowed: set[PolicyStatus]) -> None:
        if policy.status not in allowed:
            message = "This policy has already moved on. Reload the page to see it."
            raise AppError(409, "invalid_status_change", message)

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
