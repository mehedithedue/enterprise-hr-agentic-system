from datetime import date
from typing import Annotated
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, Form, Query, Request, Response, UploadFile
from pydantic import Field

from app.ai.rag.retrieval.hybrid_search import SearchMode
from app.models import Policy, PolicyCategory, PolicyStatus, Readers
from app.routes.dependencies import CurrentActor, Database, Input, Output
from app.services.policies import MAX_PDF_BYTES, PolicyHit, PolicyService

router = APIRouter(prefix="/api/policies", tags=["Policies"])


class NewPolicy(Input):
    title: str = Field(max_length=200)
    category: PolicyCategory
    version: str = Field(max_length=20)
    effective_date: date
    readers: Readers
    pdf: UploadFile


class ReadersChange(Input):
    readers: Readers


class PolicyDetails(Output):
    id: UUID
    title: str
    category: PolicyCategory
    version: str
    effective_date: date
    readers: Readers
    status: PolicyStatus
    file_name: str


class PolicyOut(PolicyDetails):
    can_open: bool


class PolicyList(Output):
    items: list[PolicyOut]
    next_cursor: str | None = None


class PolicyName(Output):
    id: UUID
    title: str
    version: str


class PolicyHitOut(Output):
    policy: PolicyName
    position: int
    number: str | None
    heading: str
    page: int
    score: float
    found_by: list[SearchMode]


class PolicyHits(Output):
    items: list[PolicyHitOut]
    next_cursor: str | None = None
    limited: bool


def policy_service(request: Request, session: Database, actor: CurrentActor) -> PolicyService:
    return PolicyService(session, actor, request.app.state.policy_index)


Policies = Annotated[PolicyService, Depends(policy_service)]


def shown(policy: Policy, policies: PolicyService) -> PolicyOut:
    details = PolicyDetails.model_validate(policy).model_dump()
    return PolicyOut(**details, can_open=policies.can_open(policy))


def found(hit: PolicyHit) -> PolicyHitOut:
    section = hit.section
    return PolicyHitOut(
        policy=PolicyName.model_validate(hit.policy),
        position=section.position,
        number=section.number,
        heading=section.heading,
        page=section.page,
        score=hit.score,
        found_by=[SearchMode(search) for search in hit.found_by],
    )


@router.get("")
def get_policies(policies: Policies) -> PolicyList:
    return PolicyList(items=[shown(policy, policies) for policy in policies.list_all()])


@router.get("/search")
def search_policies(
    policies: Policies,
    q: Annotated[str, Query(min_length=1, max_length=200)],
    mode: SearchMode = SearchMode.HYBRID,
) -> PolicyHits:
    result = policies.search(q, mode)
    return PolicyHits(items=[found(hit) for hit in result.hits], limited=result.limited)


@router.get("/{policy_id}")
def get_policy(policy_id: UUID, policies: Policies) -> PolicyOut:
    return shown(policies.get(policy_id), policies)


@router.get("/{policy_id}/file")
def get_policy_file(policy_id: UUID, policies: Policies) -> Response:
    policy = policies.get_with_pdf(policy_id)
    headers = {
        "Content-Disposition": f"inline; filename*=utf-8''{quote(policy.file_name, safe='')}",
        "X-Content-Type-Options": "nosniff",
    }
    return Response(policy.pdf, media_type="application/pdf", headers=headers)


@router.post("", status_code=201)
def post_policy(
    new: Annotated[NewPolicy, Form(media_type="multipart/form-data")], policies: Policies
) -> PolicyOut:
    details = new.model_dump(exclude={"pdf"})
    pdf = new.pdf.file.read(MAX_PDF_BYTES + 1)  # One more, so the service sees it is too big.
    file_name = new.pdf.filename or "policy.pdf"
    return shown(policies.create(**details, file_name=file_name, pdf=pdf), policies)


@router.patch("/{policy_id}")
def patch_policy(policy_id: UUID, change: ReadersChange, policies: Policies) -> PolicyOut:
    return shown(policies.change_readers(policy_id, change.readers), policies)


@router.post("/{policy_id}/publish")
def post_policy_publish(policy_id: UUID, policies: Policies) -> PolicyOut:
    return shown(policies.publish(policy_id), policies)


@router.post("/{policy_id}/retire")
def post_policy_retire(policy_id: UUID, policies: Policies) -> PolicyOut:
    return shown(policies.retire(policy_id), policies)
