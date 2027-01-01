from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.rag.embedding.index import PolicyIndex
from app.ai.rag.embedding.reindex import make_searchable
from app.models import Policy, PolicySection, PolicyStatus
from app.seeders.policies import add_policies
from tests.fakes import FakeEmbedder, FakeVectorStore


def test_making_searchable_twice_makes_no_copies(
    session: Session, index: PolicyIndex, embedder: FakeEmbedder, vectors: FakeVectorStore
):
    add_policies(session)
    sections = session.scalar(select(func.count(PolicySection.id)))

    assert make_searchable(session, index) == sections
    assert make_searchable(session, index) == 0

    assert len(vectors.spaces["fake:model"]) == sections
    assert len(embedder.asked) == sections


def test_another_model_gets_its_own_vectors(
    session: Session, index: PolicyIndex, vectors: FakeVectorStore
):
    add_policies(session)
    count = make_searchable(session, index)

    assert make_searchable(session, PolicyIndex(FakeEmbedder("fake:newer"), vectors)) == count

    assert set(vectors.spaces) == {"fake:model", "fake:newer"}


def test_only_published_policies_are_made_searchable(session: Session, index: PolicyIndex):
    add_policies(session)
    for policy in session.scalars(select(Policy)):
        policy.status = PolicyStatus.RETIRED
    session.commit()

    assert make_searchable(session, index) == 0
