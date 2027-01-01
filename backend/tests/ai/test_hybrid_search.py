"""The parts of hybrid search that need no database and no model."""

from uuid import uuid4

import pytest

from app.ai.rag.chunking.chunks import CHUNK, OVERLAP, split_into_chunks
from app.ai.rag.retrieval.hybrid_search import (
    Candidate,
    by_keywords,
    by_metadata,
    exact_sections,
    merge,
    named_policies,
    words_of,
)


def section(heading: str, text: str = "", title: str = "Sick Leave Policy", **more) -> Candidate:
    details = {"code": "HR-LEAVE-003", "category": "leave", "number": "1"} | more
    return Candidate(uuid4(), uuid4(), title=title, heading=heading, text=text, **details)


def headings(found: list[tuple[Candidate, int]]) -> list[tuple[str, int]]:
    return [(candidate.heading, rank) for candidate, rank in found]


# Chunks


def test_a_short_text_is_one_chunk():
    assert split_into_chunks("One rule.\nAnother.") == ["One rule.\nAnother."]


def test_a_long_text_is_cut_between_lines_with_some_overlap():
    lines = [f"Rule {n} says something that takes up some space here." for n in range(60)]

    chunks = split_into_chunks("\n".join(lines))

    assert len(chunks) > 2
    assert all(len(chunk) <= CHUNK for chunk in chunks)
    for before, after in zip(chunks, chunks[1:], strict=False):
        shared = [line for line in after.split("\n") if line in before.split("\n")]
        assert shared and before.endswith("\n".join(shared))
        assert len("\n".join(shared)) <= OVERLAP
    assert {line for chunk in chunks for line in chunk.split("\n")} == set(lines)


def test_a_cut_prefers_the_end_of_a_sentence():
    lines = ["This sentence goes on and on without an end"] * 20
    lines[18] = "and it ends here."
    lines += ["A new sentence starts"] * 30

    assert split_into_chunks("\n".join(lines))[0].endswith("and it ends here.")


def test_a_very_long_line_does_not_leave_a_chunk_of_only_overlap():
    first, short, long = "x" * 1000, ["a" * 60, "b" * 60], "y" * (CHUNK - 10)

    chunks = split_into_chunks("\n".join([first, *short, long, "End."]))

    assert chunks == ["\n".join([first, *short]), f"{long}\nEnd."]


def test_the_overlap_is_shorter_when_the_next_line_needs_the_room():
    first, short, long = "x" * 1000, ["a" * 60, "b" * 60], "y" * (CHUNK - 100)

    chunks = split_into_chunks("\n".join([first, *short, long]))

    assert chunks == ["\n".join([first, *short]), f"{short[1]}\n{long}"]


# Keywords


def test_rare_words_count_more_than_common_ones():
    sections = [
        section("A", "leave leave leave leave"),
        section("B", "leave and a doctor's note"),
        section("C", "leave for everyone"),
    ]

    assert headings(by_keywords("leave note", sections))[0] == ("B", 1)


def test_one_day_and_many_days_are_the_same_word():
    assert headings(by_keywords("day", [section("A", "Ten days"), section("B", "No")])) == [
        ("A", 1)
    ]


def test_an_apostrophe_does_not_make_an_extra_word():
    assert words_of("The company's rules, and HR’s") == ["company", "rule", "hr"]


def test_a_section_with_few_of_the_words_is_left_out():
    sections = [section("A", "People work in the office")]

    assert by_keywords("bring dog work", sections) == []
    assert by_keywords("the of a ?!", sections) == []


# Metadata


def test_a_heading_or_title_in_the_question_is_found():
    sections = [
        section("Carry-Over Rules", title="Annual Leave and Vacation Policy"),
        section("Purpose", title="Code of Conduct"),
    ]

    assert headings(by_metadata("what are the carry over rules", sections)) == [
        ("Carry-Over Rules", 1)
    ]
    assert headings(by_metadata("the code of conduct", sections)) == [("Purpose", 1)]
    assert by_metadata("pension", sections) == []


def test_equally_good_metadata_gets_the_same_rank():
    sections = [section("A"), section("B")]

    assert headings(by_metadata("sick leave", sections)) == [("A", 1), ("B", 1)]


@pytest.mark.parametrize("category", ["leave", "benefits"])
def test_a_category_in_the_question_puts_its_policies_first(category: str):
    sections = [
        section("Eligibility", title="Conduct", category="conduct"),
        section("Eligibility", title="Rules", category=category),
    ]

    found = by_metadata(f"{category} eligibility", sections)

    assert [(c.category, rank) for c, rank in found] == [(category, 1), ("conduct", 2)]


def test_the_word_other_does_not_mean_the_category_other():
    sections = [
        section("Eligibility", title="Conduct", category="conduct"),
        section("Eligibility", title="Rules", category="other"),
    ]

    assert [rank for _, rank in by_metadata("any other eligibility", sections)] == [1, 1]


def test_a_policy_id_names_its_policy():
    sick, other = section("A"), section("B", code="HR-CON-001")

    assert named_policies("what does hr-leave-003 say?", [sick, other]) == {sick.policy_id}
    assert named_policies("HR-XXX-999", [sick, other]) == set()
    assert named_policies("sick leave", [sick, other]) == set()


def test_a_section_number_needs_to_know_which_policy():
    fourth, fifth = section("A", number="4"), section("B", number="5")
    conduct = section("C", number="4", title="Code of Conduct", code="HR-CON-001")
    everything = [fourth, fifth, conduct]

    assert exact_sections("HR-LEAVE-003 section 4", everything) == [fourth]
    assert exact_sections("section 4 of the sick leave policy", everything) == [fourth]
    assert exact_sections("section 4", everything) == []


# Merging


def test_found_by_two_searches_beats_first_in_one():
    a, b, c = section("A"), section("B"), section("C")

    merged = merge({"semantic": [(a, 1), (b, 2)], "keyword": [(c, 1), (b, 2)]})

    assert [(m.candidate.heading, m.found_by) for m in merged] == [
        ("B", ("semantic", "keyword")),
        ("A", ("semantic",)),
        ("C", ("keyword",)),
    ]
    assert merged[0].score == pytest.approx(2 / 62, abs=0.0001)
