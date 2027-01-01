"""Two models fill the store, so search by meaning goes on when the main one stops."""

from uuid import UUID, uuid4

import pytest

from app.ai.rag.chunking.chunks import Chunk
from app.ai.rag.embedding.index import Closest, PolicyIndex
from app.errors import AppError
from tests.fakes import FakeEmbedder, FakeVectorStore


@pytest.fixture
def main() -> FakeEmbedder:
    return FakeEmbedder("fake:main")


@pytest.fixture
def backup() -> FakeEmbedder:
    return FakeEmbedder("fake:backup")


@pytest.fixture
def both(main: FakeEmbedder, backup: FakeEmbedder, vectors: FakeVectorStore) -> PolicyIndex:
    return PolicyIndex(main, vectors, cut_off=0.2, backup=backup)


def chunk(text: str = "unused vacation days", policy_id: UUID | None = None) -> Chunk:
    section_id = uuid4()
    return Chunk(uuid4(), policy_id or uuid4(), text, {"section_id": str(section_id)})


def section(of: Chunk) -> UUID:
    return UUID(str(of.metadata["section_id"]))


def test_the_backup_searches_its_own_vectors_when_the_main_model_is_down(
    both: PolicyIndex, main: FakeEmbedder, backup: FakeEmbedder, vectors: FakeVectorStore
):
    stored = chunk()
    both.add([stored])
    assert set(vectors.spaces) == {"fake:main", "fake:backup"}
    main.broken = True

    assert both.search("vacation days", [stored.policy_id], 5) == Closest(
        [section(stored)], "fake:backup"
    )
    assert backup.asked[-1] == "vacation days"


def test_the_backup_is_not_asked_while_the_main_model_works(
    both: PolicyIndex, backup: FakeEmbedder
):
    stored = chunk()
    both.add([stored])

    assert both.search("vacation days", [stored.policy_id], 5) == Closest(
        [section(stored)], "fake:main"
    )
    assert "vacation days" not in backup.asked


def test_the_backup_only_looks_in_the_policies_it_is_given(both: PolicyIndex, main: FakeEmbedder):
    hidden, open_to_all = chunk(), chunk("parking")
    both.add([hidden, open_to_all])
    main.broken = True

    assert both.search("vacation days", [open_to_all.policy_id], 5).section_ids == []


def test_search_is_down_when_both_models_are(
    both: PolicyIndex, main: FakeEmbedder, backup: FakeEmbedder
):
    main.broken = backup.broken = True

    with pytest.raises(AppError) as failed:
        both.search("vacation days", [uuid4()], 5)

    assert failed.value.code == "search_unavailable"


def test_adding_needs_the_main_model(both: PolicyIndex, main: FakeEmbedder):
    main.broken = True

    with pytest.raises(AppError):
        both.add([chunk()])


def test_adding_goes_on_without_the_backup_and_syncing_fills_it_later(
    both: PolicyIndex, backup: FakeEmbedder, vectors: FakeVectorStore, caplog
):
    stored = chunk()
    backup.broken = True
    both.add([stored])
    assert "make index" in caplog.text

    backup.broken = False
    assert both.sync({stored.policy_id: [stored]}, []) == 1
    assert set(vectors.spaces["fake:backup"]) == {stored.id}
    assert both.sync({stored.policy_id: [stored]}, []) == 0


def test_the_backup_is_filled_even_when_the_main_model_is_down(
    both: PolicyIndex, main: FakeEmbedder, vectors: FakeVectorStore
):
    stored = chunk()
    main.broken = True

    with pytest.raises(AppError):  # So `make index` says that something is missing
        both.sync({stored.policy_id: [stored]}, [])

    assert set(vectors.spaces["fake:backup"]) == {stored.id}


def test_a_retired_policy_leaves_both(both: PolicyIndex, vectors: FakeVectorStore):
    first, second = chunk(), chunk()
    both.add([first, second])

    both.remove(first.policy_id)
    both.sync({}, [second.policy_id])

    assert vectors.spaces == {"fake:main": {}, "fake:backup": {}}
