"""Splitting a PDF into sections, mostly with the real ones in policies/."""

import re

import pytest

from app.ai.rag.chunking.pdf_sections import MAX_SECTION, TextSection, split_pdf
from app.seeders.policies import POLICIES
from tests.pdfs import make_pdf


def sections(file_name: str) -> dict[str | None, TextSection]:
    return {s.number: s for s in split_pdf((POLICIES / file_name).read_bytes())}


def test_each_numbered_section_keeps_its_number_heading_and_page():
    found = sections("annual-leave.pdf")

    assert list(found) == [None, *map(str, range(1, 13))]
    assert (found["4"].heading, found["4"].page) == ("Carry-Over Rules", 2)
    assert (found[None].heading, found[None].page) == ("Annual Leave and Vacation Policy", 1)
    assert "Applies to: Permanent full-time" in found[None].text


def test_a_section_that_continues_on_the_next_page_is_one_section():
    illness = sections("annual-leave.pdf")["9"]

    assert illness.page == 3
    assert illness.text.startswith("Employees who become ill")
    assert "reclassified as sick leave.\nSupporting medical documentation" in illness.text
    assert illness.text.endswith("restored.")


def test_table_rows_stay_whole_and_together():
    notice = sections("annual-leave.pdf")["5"].text

    assert "1–2 working days 3 business days\n3–5 working days 2 weeks\n" in notice


@pytest.mark.parametrize("file", sorted(POLICIES.iterdir()), ids=lambda file: file.stem)
def test_every_policy_is_split_in_order_without_footers_or_loose_bullets(file):
    found = split_pdf(file.read_bytes())

    numbers = [int(s.number) for s in found if s.number]
    assert numbers == list(range(1, len(numbers) + 1))
    assert len(numbers) >= 5
    for section in found:
        assert not re.search(r"Page \d+ of \d+|Internal$|^\W+$", section.text, re.MULTILINE)


def test_headings_without_numbers_work_too():
    pdf = make_pdf("# Breaks\nTake one every day.\nIt is paid.", "Ask first.\n# Lunch\nAt noon.")

    assert split_pdf(pdf) == [
        TextSection(None, "Breaks", 1, "Take one every day.\nIt is paid.\nAsk first."),
        TextSection(None, "Lunch", 2, "At noon."),
    ]


def test_a_pdf_without_headings_has_one_section_for_each_page():
    assert split_pdf(make_pdf("First.", "", "Third.")) == [
        TextSection(None, "Page 1", 1, "First."),
        TextSection(None, "Page 3", 3, "Third."),
    ]


def test_a_numbered_list_is_not_a_row_of_headings():
    found = split_pdf(make_pdf("# 1. Steps\n1. Ask your manager.\n2. Wait."))

    assert [(s.number, s.text) for s in found] == [("1", "1. Ask your manager.\n2. Wait.")]


def test_a_very_long_section_is_cut_between_lines():
    lines = [f"Rule {n} says something that takes up some space." for n in range(150)]
    pages = ["\n".join(lines[start : start + 30]) for start in range(0, 150, 30)]

    found = split_pdf(make_pdf("# 2.1 Rules\n" + pages[0], *pages[1:]))

    assert len(found) > 1
    assert {(s.number, s.heading) for s in found} == {("2.1", "Rules")}
    assert all(len(s.text) <= MAX_SECTION for s in found)
    assert "\n".join(s.text for s in found) == "\n".join(lines)
    assert found[-1].page > found[0].page
