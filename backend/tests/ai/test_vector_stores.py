"""What every vector store must do. A new adapter only has to be added to the list here."""

from pathlib import Path
from uuid import UUID, uuid4

import chromadb
import pytest

from app.ai.adapters.chroma_store import ChromaVectorStore, chroma_at
from app.ai.ports import AIError, Match, Vector, VectorStore
from tests.fakes import FakeVectorStore

SPACE = "openai:text-embedding-3-small"
LEAVE, PAY = uuid4(), uuid4()
NORTH, NORTH_EAST, EAST = [0.0, 2.0], [1.0, 1.0], [3.0, 0.0]


@pytest.fixture(params=["fake", "chroma"])
def store(request: pytest.FixtureRequest, tmp_path: Path) -> VectorStore:
    if request.param == "fake":
        return FakeVectorStore()
    return ChromaVectorStore(lambda: chromadb.PersistentClient(tmp_path))


def vector(group: UUID, values: list[float]) -> Vector:
    return Vector(uuid4(), group, values, {"page": 1})


def ids(matches: list[Match]) -> list[UUID]:
    return [match.id for match in matches]


def test_the_closest_come_first_with_their_cosine_similarity(store: VectorStore):
    north, both, east = (vector(LEAVE, v) for v in (NORTH, NORTH_EAST, EAST))
    store.put(SPACE, [east, north, both])

    matches = store.search(SPACE, [0.0, 1.0], [LEAVE], limit=5)

    assert ids(matches) == [north.id, both.id, east.id]
    assert [match.score for match in matches] == pytest.approx([1, 0.707, 0], abs=0.001)
    assert ids(store.search(SPACE, [0.0, 1.0], [LEAVE], limit=1)) == [north.id]


def test_only_the_named_groups_are_searched_before_the_limit(store: VectorStore):
    private = [vector(PAY, NORTH) for _ in range(20)]
    public = vector(LEAVE, EAST)
    store.put(SPACE, [*private, public])

    assert ids(store.search(SPACE, NORTH, [LEAVE], limit=5)) == [public.id]
    assert store.search(SPACE, NORTH, [], limit=5) == []


def test_putting_the_same_id_again_replaces_it(store: VectorStore):
    first = vector(LEAVE, NORTH)
    store.put(SPACE, [first])
    store.put(SPACE, [Vector(first.id, LEAVE, EAST, {"page": 2})])

    assert store.search(SPACE, EAST, [LEAVE], limit=5) == [Match(first.id, 1, {"page": 2})]


def test_removing_a_group_leaves_the_others(store: VectorStore):
    leave, pay = vector(LEAVE, NORTH), vector(PAY, NORTH)
    store.put(SPACE, [leave, pay])

    store.remove(SPACE, PAY)

    assert store.contents(SPACE) == {LEAVE: {leave.id}}


def test_models_with_another_length_do_not_mix(store: VectorStore):
    short, long = vector(LEAVE, NORTH), vector(LEAVE, [1.0, 2.0, 3.0])
    store.put("a:short", [short])
    store.put("b:long", [long])

    assert ids(store.search("b:long", [1.0, 2.0, 3.0], [LEAVE], limit=5)) == [long.id]


def test_nothing_stored_finds_nothing(store: VectorStore):
    store.put(SPACE, [])

    assert store.contents(SPACE) == {}
    assert store.search(SPACE, NORTH, [LEAVE], limit=5) == []


def test_a_chroma_server_that_is_not_running_is_an_ai_error():
    with pytest.raises(AIError):
        chroma_at("http://localhost:9").search(SPACE, NORTH, [LEAVE], limit=5)
