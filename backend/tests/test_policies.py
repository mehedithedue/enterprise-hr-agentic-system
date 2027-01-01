from collections.abc import Callable
from datetime import date
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.ports import Match
from app.ai.rag.embedding.index import PolicyIndex
from app.models import AuditRecord, AuditResult, Policy, PolicyCategory, Readers
from app.services.permissions import Actor
from app.services.policies import PolicyService
from tests.conftest import SignIn
from tests.fakes import FakeEmbedder, FakeVectorStore
from tests.pdfs import make_pdf

POLICIES = "/api/policies"
DETAILS = {
    "title": "Annual leave",
    "category": "leave",
    "version": "1.0",
    "effective_date": "2027-01-01",
    "readers": "everyone",
}
PDF = make_pdf(
    "Read this before you plan your year.",
    "Everyone gets 20 annual days.",
    "Carry-over: up to 5 unused days move to next year.",
)


def add(client: TestClient, pdf: bytes = PDF, name: str = "leave.pdf", **details: str) -> Response:
    return client.post(POLICIES, data=DETAILS | details, files={"pdf": (name, pdf)})


@pytest.fixture
def hana(sign_in: SignIn) -> TestClient:
    return sign_in("hana")


@pytest.fixture
def publish(hana: TestClient) -> Callable[..., str]:
    def add_and_publish(text: str | None = None, **details: str) -> str:
        created = add(hana, make_pdf(text) if text else PDF, **details)
        assert created.status_code == 201, created.text
        policy_id = created.json()["id"]
        assert hana.post(f"{POLICIES}/{policy_id}/publish").status_code == 200
        return policy_id

    return add_and_publish


def titles(client: TestClient) -> list[tuple[str, str, str]]:
    items = client.get(POLICIES).json()["items"]
    return [(p["title"], p["version"], p["status"]) for p in items]


def found(client: TestClient, words: str) -> list[tuple[str, int]]:
    response = client.get(f"{POLICIES}/search", params={"q": words})
    assert response.status_code == 200, response.text
    return [(hit["policy"]["title"], hit["page"]) for hit in response.json()["items"]]


def test_hr_adds_a_policy_and_it_starts_as_a_draft(hana: TestClient, sign_in: SignIn):
    policy = add(hana).json()
    policy_id = policy.pop("id")

    assert policy == DETAILS | {"status": "draft", "file_name": "leave.pdf", "can_open": True}
    sara = sign_in("sara")
    assert titles(sara) == []
    assert found(sara, "carry-over") == []
    assert sara.get(f"{POLICIES}/{policy_id}").status_code == 404
    assert sara.get(f"{POLICIES}/{policy_id}/file").status_code == 404
    assert hana.get(f"{POLICIES}/{policy_id}/file").content == PDF


def test_a_published_policy_can_be_read_and_searched(sign_in: SignIn, publish):
    policy_id = publish()
    sara = sign_in("sara")

    assert titles(sara) == [("Annual leave", "1.0", "published")]
    file = sara.get(f"{POLICIES}/{policy_id}/file")
    assert file.content == PDF
    assert file.headers["content-type"] == "application/pdf"
    assert file.headers["cache-control"] == "no-store"
    hits = sara.get(f"{POLICIES}/search", params={"q": "Unused DAYS"}).json()["items"]
    assert hits[0].pop("score") > hits[1].pop("score")  # Page 2 only has "days"
    assert hits == [
        {
            "policy": {"id": policy_id, "title": "Annual leave", "version": "1.0"},
            "position": page,
            "number": None,
            "heading": f"Page {page}",
            "page": page,
            "found_by": ["semantic", "keyword"],
        }
        for page in (3, 2)
    ]


@pytest.mark.parametrize(
    ("pdf", "reason"),
    [
        (b"", "isn't a PDF"),
        (b"MZ this is a program", "isn't a PDF"),
        (b"%PDF-1.7 broken", "can't read"),
        (make_pdf("", ""), "scan"),
        (b"%PDF-" + b"0" * (10 * 1024 * 1024), "10 MB"),
    ],
    ids=["empty", "another type", "broken", "scanned", "too big"],
)
def test_a_file_we_can_not_use_is_explained(hana: TestClient, pdf: bytes, reason: str):
    response = add(hana, pdf)

    assert response.status_code == 422
    assert reason in response.json()["error"]["fields"]["pdf"]
    assert titles(hana) == []


def test_a_file_name_can_not_choose_a_path_or_a_header(hana: TestClient):
    policy = add(hana, name='../../"été"; x=1.pdf').json()

    assert "/" not in policy["file_name"]
    sent = hana.get(f"{POLICIES}/{policy['id']}/file").headers["content-disposition"]
    assert sent.startswith("inline; filename*=utf-8''")
    assert sent.count(";") == 1


@pytest.mark.parametrize("missing", ["readers", "category", "title", "version", "effective_date"])
def test_a_policy_needs_every_detail(hana: TestClient, missing: str):
    details = {field: value for field, value in DETAILS.items() if field != missing}

    response = hana.post(POLICIES, data=details, files={"pdf": ("leave.pdf", PDF)})

    assert response.status_code == 422
    assert missing in response.json()["error"]["fields"]
    assert titles(hana) == []


@pytest.mark.parametrize("field", ["title", "version"])
def test_empty_details_are_refused(hana: TestClient, field: str):
    response = add(hana, **{field: "   "})

    assert response.status_code == 422
    assert field in response.json()["error"]["fields"]


def test_a_private_policy_is_only_for_its_readers(session: Session, sign_in: SignIn, publish):
    private = publish(title="Pay reviews", readers="managers", text="Reviews happen in April.")
    for_hr = publish(title="Investigations", readers="hr", text="Reviews are confidential.")

    # The same words: what each person finds, sees listed, and can open.
    seen = {}
    for name in ("sara", "maya", "hana", "alex"):
        client = sign_in(name)
        opened = [client.get(f"{POLICIES}/{p}/file").status_code for p in (private, for_hr)]
        seen[name] = (sorted(found(client, "reviews")), len(titles(client)), opened)

    assert seen == {
        "sara": ([], 0, [404, 404]),
        "maya": ([("Pay reviews", 1)], 1, [200, 404]),
        "hana": ([("Investigations", 1), ("Pay reviews", 1)], 2, [200, 200]),
        "alex": ([], 2, [404, 404]),  # Can change who reads them, so sees that they exist
    }
    denied = select(AuditRecord).filter_by(action="policy.read", result=AuditResult.DENIED)
    assert len(session.scalars(denied).all()) == 5


def test_a_hidden_policy_looks_like_one_that_does_not_exist(sign_in: SignIn, publish):
    private = publish(readers="hr")
    sara = sign_in("sara")

    hidden, missing = (sara.get(f"{POLICIES}/{p}") for p in (private, uuid4()))

    assert (hidden.status_code, hidden.json()) == (missing.status_code, missing.json())


def test_a_retired_policy_is_never_found(hana: TestClient, sign_in: SignIn, publish):
    policy_id = publish()

    assert hana.post(f"{POLICIES}/{policy_id}/retire").json()["status"] == "retired"

    assert found(sign_in("sara"), "carry-over") == []
    assert titles(sign_in("sara")) == []
    assert found(hana, "carry-over") == []  # HR can open it, but search quotes only current text
    assert titles(hana) == [("Annual leave", "1.0", "retired")]


def test_a_new_version_replaces_the_old_one(hana: TestClient, sign_in: SignIn, publish):
    publish()
    publish(version="2.0", text="Up to 8 unused days move to next year.")

    assert titles(sign_in("sara")) == [("Annual leave", "2.0", "published")]
    assert sorted(titles(hana)) == [
        ("Annual leave", "1.0", "retired"),
        ("Annual leave", "2.0", "published"),
    ]


def test_the_same_version_can_not_be_added_twice(hana: TestClient):
    add(hana)

    response = add(hana)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "policy_exists"


def test_a_retired_policy_stays_retired(hana: TestClient, publish):
    policy_id = publish()
    hana.post(f"{POLICIES}/{policy_id}/retire")

    for step in ("publish", "retire"):
        response = hana.post(f"{POLICIES}/{policy_id}/{step}")
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "invalid_status_change"


def test_only_hr_manages_policies(session: Session, sign_in: SignIn, publish):
    policy_id = publish()

    for name in ("sara", "maya", "alex"):
        client = sign_in(name)
        answers = [
            add(client, title="Free Fridays"),
            client.post(f"{POLICIES}/{policy_id}/publish"),
            client.post(f"{POLICIES}/{policy_id}/retire"),
        ]
        assert [a.status_code for a in answers] == [403, 403, 403]

    assert titles(sign_in("sara")) == [("Annual leave", "1.0", "published")]
    records = session.scalars(
        select(AuditRecord).where(AuditRecord.record_type == "policy").order_by(AuditRecord.at)
    ).all()
    allowed = [r.action for r in records if r.result == AuditResult.ALLOWED]
    assert allowed == ["policy.create", "policy.publish"]
    assert len(records) == 2 + 9


@pytest.mark.parametrize("words", ["pension", "the of a", "?!"])
def test_words_that_match_nothing_find_nothing(sign_in: SignIn, publish, words: str):
    publish()

    assert found(sign_in("sara"), words) == []


@pytest.mark.parametrize("name", ["hana", "alex"])
def test_changing_the_readers_works_at_once_in_both_directions(
    session: Session, sign_in: SignIn, publish, name: str
):
    policy_id = publish(readers="managers")
    changer, sara = sign_in(name), sign_in("sara")

    def sara_gets() -> tuple[int, int, bool]:
        file = sara.get(f"{POLICIES}/{policy_id}/file").status_code
        return file, len(titles(sara)), bool(found(sara, "unused days"))

    assert sara_gets() == (404, 0, False)

    opened = changer.patch(f"{POLICIES}/{policy_id}", json={"readers": "everyone"})
    assert (opened.status_code, opened.json()["readers"]) == (200, "everyone")
    assert sara_gets() == (200, 1, True)

    changer.patch(f"{POLICIES}/{policy_id}", json={"readers": "managers"})
    assert sara_gets() == (404, 0, False)

    changes = session.scalars(select(AuditRecord).filter_by(action="policy.change_readers")).all()
    assert sorted(change.reason for change in changes) == [
        "from everyone to managers",
        "from managers to everyone",
    ]


def test_a_system_administrator_opens_a_pdf_only_as_one_of_its_readers(sign_in: SignIn, publish):
    policy_id = publish(readers="hr")
    alex = sign_in("alex")

    assert alex.get(f"{POLICIES}/{policy_id}").json()["can_open"] is False
    assert alex.get(f"{POLICIES}/{policy_id}/file").status_code == 404

    alex.patch(f"{POLICIES}/{policy_id}", json={"readers": "everyone"})

    assert alex.get(f"{POLICIES}/{policy_id}").json()["can_open"] is True
    assert alex.get(f"{POLICIES}/{policy_id}/file").status_code == 200


@pytest.mark.parametrize("name", ["sara", "maya"])
def test_nobody_else_changes_the_readers(session: Session, sign_in: SignIn, publish, name: str):
    policy_id = publish(readers="everyone")

    response = sign_in(name).patch(f"{POLICIES}/{policy_id}", json={"readers": "hr"})

    assert response.status_code == 403
    assert titles(sign_in("sara")) == [("Annual leave", "1.0", "published")]
    record = session.scalars(select(AuditRecord).filter_by(action="policy.change_readers")).one()
    assert record.result == AuditResult.DENIED


@pytest.mark.parametrize("body", [{}, {"readers": "friends"}, {"readers": "hr", "title": "New"}])
def test_only_known_readers_can_be_chosen(hana: TestClient, publish, body: dict):
    policy_id = publish()

    assert hana.patch(f"{POLICIES}/{policy_id}", json=body).status_code == 422
    assert hana.get(f"{POLICIES}/{policy_id}").json()["readers"] == "everyone"


def test_the_readers_of_a_retired_policy_can_not_change(hana: TestClient, publish):
    policy_id = publish()
    hana.post(f"{POLICIES}/{policy_id}/retire")

    response = hana.patch(f"{POLICIES}/{policy_id}", json={"readers": "hr"})

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "invalid_status_change"


def test_search_finds_the_same_meaning_in_other_words(sign_in: SignIn, publish):
    publish(text="# 4. Carry-over\nUp to 5 unused vacation days move to next year.")

    hits = sign_in("sara").get(f"{POLICIES}/search?q=leftover holidays").json()["items"]

    assert [(hit["number"], hit["heading"]) for hit in hits] == [("4", "Carry-over")]


def test_a_draft_is_never_sent_to_the_model(hana: TestClient, embedder: FakeEmbedder):
    policy_id = add(hana).json()["id"]
    assert embedder.asked == []

    hana.post(f"{POLICIES}/{policy_id}/publish")

    assert len(embedder.asked) == 3
    assert embedder.asked[2].startswith("Annual leave\nPage 3\nCarry-over")


def stored(vectors: FakeVectorStore) -> set[str]:
    return {str(vector.group) for space in vectors.spaces.values() for vector in space.values()}


def test_retiring_or_replacing_a_policy_removes_its_vectors(
    hana: TestClient, publish, vectors: FakeVectorStore
):
    publish()
    second = publish(version="2.0", text="Up to 8 unused days.")
    assert stored(vectors) == {second}

    hana.post(f"{POLICIES}/{second}/retire")

    assert stored(vectors) == set()


def test_leftover_vectors_of_a_retired_policy_are_never_found(
    hana: TestClient, publish, vectors: FakeVectorStore
):
    policy_id = publish()
    vectors.broken = True

    assert hana.post(f"{POLICIES}/{policy_id}/retire").status_code == 200

    vectors.broken = False
    assert stored(vectors) == {policy_id}
    assert found(hana, "unused days") == []


def test_a_policy_made_private_during_the_search_is_not_shown(
    session: Session, sign_in: SignIn, publish, vectors: FakeVectorStore, monkeypatch
):
    policy_id = publish()
    sara = sign_in("sara")
    search = vectors.search

    def meanwhile(*args) -> list[Match]:
        session.get_one(Policy, UUID(policy_id)).readers = Readers.HR
        session.commit()
        return search(*args)

    monkeypatch.setattr(vectors, "search", meanwhile)

    assert found(sara, "unused days") == []


@pytest.mark.parametrize("part", ["embedder", "vectors"])
def test_a_policy_stays_a_draft_when_the_model_or_the_store_is_down(
    session: Session, hana: TestClient, request: pytest.FixtureRequest, part: str
):
    policy_id = add(hana).json()["id"]
    request.getfixturevalue(part).broken = True

    response = hana.post(f"{POLICIES}/{policy_id}/publish")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "search_unavailable"
    assert titles(hana) == [("Annual leave", "1.0", "draft")]
    assert session.scalars(select(AuditRecord).filter_by(action="policy.publish")).all() == []


@pytest.mark.parametrize("part", ["embedder", "vectors"])
def test_search_goes_on_with_words_when_meaning_is_down(
    sign_in: SignIn, publish, request: pytest.FixtureRequest, part: str
):
    publish()
    sara = sign_in("sara")
    assert sara.get(f"{POLICIES}/search?q=unused days").json()["limited"] is False
    request.getfixturevalue(part).broken = True

    response = sara.get(f"{POLICIES}/search?q=unused days")

    assert response.status_code == 200
    assert response.json()["limited"] is True
    assert response.json()["items"]
    assert all("semantic" not in hit["found_by"] for hit in response.json()["items"])


def test_finding_nothing_also_says_that_search_was_limited(
    sign_in: SignIn, publish, embedder: FakeEmbedder
):
    publish()
    embedder.broken = True

    answer = sign_in("sara").get(f"{POLICIES}/search?q=spaceship").json()

    assert (answer["items"], answer["limited"]) == ([], True)


def test_a_limited_search_still_hides_private_policies(
    sign_in: SignIn, publish, embedder: FakeEmbedder
):
    publish(readers="hr")
    embedder.broken = True

    assert sign_in("sara").get(f"{POLICIES}/search?q=unused days").json()["items"] == []
    assert sign_in("hana").get(f"{POLICIES}/search?q=unused days").json()["items"]


@pytest.mark.parametrize("part", ["embedder", "vectors"])
def test_only_meaning_says_when_it_is_down(
    sign_in: SignIn, publish, request: pytest.FixtureRequest, part: str
):
    publish()
    request.getfixturevalue(part).broken = True

    response = sign_in("sara").get(f"{POLICIES}/search?q=unused days&mode=semantic")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "search_unavailable"


def test_nothing_is_open_in_the_database_while_the_model_works(
    session: Session, actor: Callable[[str], Actor]
):
    class Watching(FakeEmbedder):
        def embed(self, texts: list[str]) -> list[list[float]]:
            assert not session.in_transaction()
            return super().embed(texts)

    embedder = Watching()
    policies = PolicyService(
        session, actor("hana"), PolicyIndex(embedder, FakeVectorStore(), cut_off=0.2)
    )
    details = (PolicyCategory.LEAVE, "1.0", date(2027, 1, 1), Readers.EVERYONE, "a.pdf", PDF)
    policies.publish(policies.create("Annual leave", *details).id)

    assert policies.search("unused days").hits
    assert len(embedder.asked) == 4


def results(client: TestClient, question: str, mode: str = "hybrid") -> list[tuple[str, list]]:
    answer = client.get(f"{POLICIES}/search", params={"q": question, "mode": mode})
    assert answer.status_code == 200, answer.text
    return [(hit["heading"], hit["found_by"]) for hit in answer.json()["items"]]


HANDBOOK = (
    "# Sick Leave\nPolicy ID: HR-LEAVE-003\n# 1. Reporting\nCall your boss.\n# 2. Pay\nIt is paid."
)


def test_each_kind_of_search_can_be_used_alone(sign_in: SignIn, publish):
    publish(text=HANDBOOK, title="Sick Leave Policy")
    sara = sign_in("sara")

    assert results(sara, "call your boss", "semantic")[0] == ("Reporting", ["semantic"])
    assert results(sara, "call your boss", "keyword") == [("Reporting", ["keyword"])]
    assert results(sara, "call your boss", "metadata") == []
    assert results(sara, "reporting", "metadata") == [("Reporting", ["metadata"])]
    assert results(sara, "reporting")[0] == ("Reporting", ["semantic", "keyword", "metadata"])
    assert sara.get(f"{POLICIES}/search?q=x&mode=magic").status_code == 422


def test_naming_a_policy_and_section_puts_it_first(sign_in: SignIn, publish):
    publish(text=HANDBOOK, title="Sick Leave Policy")
    publish(text="# 2. Pay\nPay pay pay section.", title="Pay reviews")
    sara = sign_in("sara")

    hits = sara.get(f"{POLICIES}/search?q=HR-LEAVE-003 section 2 pay").json()["items"]

    assert (hits[0]["policy"]["title"], hits[0]["heading"]) == ("Sick Leave Policy", "Pay")
    assert {hit["policy"]["title"] for hit in hits} == {"Sick Leave Policy"}


def test_a_policy_that_mentions_another_id_is_not_that_policy(sign_in: SignIn, publish):
    publish(text=HANDBOOK, title="Sick Leave Policy")
    publish(text="# 1. Parking\nRead this with HR-LEAVE-003.\nPay for a space.", title="Parking")

    hits = sign_in("sara").get(f"{POLICIES}/search?q=HR-LEAVE-003 pay").json()["items"]

    assert {hit["policy"]["title"] for hit in hits} == {"Sick Leave Policy"}


@pytest.mark.parametrize("mode", ["hybrid", "semantic", "keyword", "metadata"])
def test_a_hidden_policy_id_looks_like_one_that_does_not_exist(sign_in: SignIn, publish, mode: str):
    publish(text=HANDBOOK, title="Sick Leave Policy", readers="hr")
    publish(text="# 1. Gifts\nAsk first.", title="Conduct")
    sara = sign_in("sara")

    assert results(sara, "gifts", mode) != []
    # Nothing, and not the next best policy, which would look like an answer about this one.
    assert results(sara, "HR-LEAVE-003 gifts", mode) == []
    assert results(sara, "HR-NOPE-003 gifts", mode) == []
    assert results(sign_in("hana"), "HR-LEAVE-003", mode) != []


def test_an_unknown_policy_id_next_to_a_known_one_changes_nothing(sign_in: SignIn, publish):
    publish(text=HANDBOOK, title="Sick Leave Policy")
    publish(text="# 1. Gifts\nAsk first.", title="Conduct")
    sara = sign_in("sara")

    both = results(sara, "HR-LEAVE-003 and HR-NOPE-003 gifts")

    assert {heading for heading, _ in both} <= {"Sick Leave", "Reporting", "Pay"}
    assert both != []


def test_a_policy_id_that_finds_nothing_is_not_sent_to_the_model(
    sign_in: SignIn, publish, embedder: FakeEmbedder
):
    publish(text=HANDBOOK, title="Sick Leave Policy", readers="hr")
    embedder.asked.clear()

    assert results(sign_in("sara"), "HR-LEAVE-003") == []
    assert embedder.asked == []


def test_a_long_section_is_found_by_any_part_and_shown_once(
    sign_in: SignIn, publish, vectors: FakeVectorStore
):
    filler = "\n".join(f"Line {n} is about ordinary things at the office." for n in range(28))
    publish(text=f"# 3. Office\n{filler}\nBicycles stay outside.\n{filler}"[:2400])

    assert len(vectors.spaces["fake:model"]) > 1
    assert [h for h, _ in results(sign_in("sara"), "bicycles outside", "semantic")] == ["Office"]


def test_chunks_carry_metadata_but_not_text_status_or_readers(publish, vectors: FakeVectorStore):
    policy_id = publish(text=HANDBOOK, title="Sick Leave Policy")

    [vector] = [v for v in vectors.spaces["fake:model"].values() if v.metadata["heading"] == "Pay"]
    section_id = vector.metadata.pop("section_id")

    assert UUID(str(section_id))
    assert str(vector.group) == policy_id
    assert vector.metadata == {
        "policy": "Sick Leave Policy",
        "policy_code": "HR-LEAVE-003",
        "category": "leave",
        "version": "1.0",
        "section": "2",
        "heading": "Pay",
        "page": 1,
        "chunk": 1,
    }
