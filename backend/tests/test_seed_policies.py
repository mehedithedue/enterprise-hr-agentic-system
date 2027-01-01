import pytest
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.ai.rag.embedding.index import PolicyIndex
from app.ai.rag.embedding.reindex import make_searchable
from app.models import (
    Policy,
    PolicyCategory,
    PolicySection,
    PolicyStatus,
    Readers,
)
from app.seeders.policies import POLICIES, add_policies, split_policies
from tests.conftest import SignIn


def test_every_pdf_is_added_with_its_readers(session: Session):
    assert add_policies(session) == 20

    policies = session.scalars(select(Policy)).all()
    assert {policy.file_name for policy in policies} == {file.name for file in POLICIES.iterdir()}
    assert {p.file_name: p.readers for p in policies if p.readers is not Readers.EVERYONE} == {
        "team-leave-planning.pdf": Readers.MANAGERS,
        "performance-concerns.pdf": Readers.MANAGERS,
        "termination-and-layoffs.pdf": Readers.MANAGERS,
        "workplace-investigations.pdf": Readers.HR,
    }
    assert {policy.category for policy in policies} == set(PolicyCategory)
    assert all(page.text for policy in policies for page in policy.sections)


def test_adding_again_keeps_what_hr_changed(session: Session):
    add_policies(session)
    policy = session.scalars(select(Policy).limit(1)).one()
    policy.status = PolicyStatus.RETIRED
    session.commit()

    assert add_policies(session) == 0

    session.refresh(policy)
    assert policy.status is PolicyStatus.RETIRED


@pytest.mark.parametrize(
    ("name", "may_read"),
    [
        ("sara", {Readers.EVERYONE}),
        ("maya", {Readers.EVERYONE, Readers.MANAGERS}),
        ("hana", set(Readers)),
        ("alex", {Readers.EVERYONE}),
    ],
)
def test_each_person_opens_only_the_policies_meant_for_them(
    session: Session, sign_in: SignIn, name: str, may_read: set[Readers]
):
    add_policies(session)
    policies = session.execute(select(Policy.id, Policy.title, Policy.readers)).all()
    client = sign_in(name)

    opened = {
        title
        for policy_id, title, _ in policies
        if client.get(f"/api/policies/{policy_id}/file").status_code == 200
    }
    policies_shown = client.get("/api/policies").json()["items"]
    said_to_open = {policy["title"] for policy in policies_shown if policy["can_open"]}

    assert (
        opened == said_to_open == {title for _, title, readers in policies if readers in may_read}
    )


def test_managers_find_termination_and_employees_do_not(
    session: Session, sign_in: SignIn, index: PolicyIndex
):
    add_policies(session)
    make_searchable(session, index)
    title = "Termination and Temporary Layoff Procedure"

    def found(name: str) -> list[str]:
        hits = sign_in(name).get("/api/policies/search?q=temporary layoff").json()["items"]
        return [hit["policy"]["title"] for hit in hits]

    assert title not in found("sara")
    assert found("maya")[0] == title


def test_the_database_decides_who_can_open_a_policy(
    session: Session, sign_in: SignIn, index: PolicyIndex
):
    add_policies(session)
    make_searchable(session, index)
    title = "Termination and Temporary Layoff Procedure"
    policy = session.scalars(select(Policy).filter_by(title=title)).one()
    sara = sign_in("sara")
    assert sara.get(f"/api/policies/{policy.id}/file").status_code == 404

    policy.readers = Readers.EVERYONE
    session.commit()

    assert sara.get(f"/api/policies/{policy.id}/file").status_code == 200
    hits = sara.get("/api/policies/search?q=temporary layoff").json()["items"]
    assert hits[0]["policy"]["title"] == title


def test_policies_from_before_sections_are_split_again(session: Session):
    add_policies(session)
    session.execute(delete(PolicySection))  # What the migration leaves behind
    session.execute(update(Policy).values(code=None))
    session.commit()

    split_policies(session)
    split_policies(session)

    assert session.scalar(select(func.count(PolicySection.id))) == 185
    codes = session.scalars(select(Policy.code)).all()
    assert len(set(codes)) == 20
    assert None not in codes
