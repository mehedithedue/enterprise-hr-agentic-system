import re
from collections import Counter
from dataclasses import dataclass
from io import BytesIO
from math import hypot
from textwrap import wrap
from typing import Any

from pypdf import PageObject, PdfReader
from pypdf.errors import PyPdfError

MAX_SECTION = 4000  # Characters, about 1,000 tokens. Longer sections are cut between lines.
NUMBERED = re.compile(r"(\d{1,2}(?:\.\d{1,2})+|\d{1,2}(?=[.)]))[.)]?\s+(.+)")
POLICY_CODE = re.compile(r"\b[A-Z]{2,}(?:-[A-Z]{2,})+-\d+\b")  # Such as HR-LEAVE-001
# Only a line of its own says which policy this is. Any other ID in the text is another policy.
PRINTED_CODE = re.compile(rf"^Policy ID:\s*({POLICY_CODE.pattern})\s*$", re.I | re.M)
# What is left of a list when its text is read separately: "•", "2." or "b)".
LOOSE_MARK = re.compile(r"\W*|(?:\d{1,2}|[a-z])[.)]")


@dataclass(frozen=True)
class Line:
    text: str
    page: int
    size: float
    bold: bool


@dataclass(frozen=True)
class TextSection:
    number: str | None
    heading: str
    page: int  # Where it starts
    text: str


def split_pdf(pdf: bytes) -> list[TextSection]:
    """The sections under each heading, or the pages when there are no headings.

    Raises ValueError, with words for the person, if there is no text.
    """
    lines = _without_repeated_edges(_read_lines(pdf))
    sizes: Counter[float] = Counter()
    for line in lines:
        sizes[line.size] += len(line.text)
    body = sizes.most_common(1)[0][0]

    sections: list[TextSection] = []
    heading: list[Line] = []
    under: list[Line] = []
    for line in lines:
        if not _is_heading(line, body):
            under.append(line)
        elif heading and not under and _continues(heading[-1], line):
            heading.append(line)
        else:
            sections += _make_sections(heading, under)
            heading, under = [line], []
    return sections + _make_sections(heading, under)


def printed_code(first_section: str) -> str | None:
    """The policy ID from a line such as "Policy ID: HR-LEAVE-001"."""
    found = PRINTED_CODE.search(first_section)
    return found[1].upper() if found else None


def _read_lines(pdf: bytes) -> list[Line]:
    if not pdf.startswith(b"%PDF-"):
        raise ValueError("This file isn't a PDF.")
    try:
        pages = PdfReader(BytesIO(pdf)).pages
        lines = [line for n, page in enumerate(pages, start=1) for line in _lines_of(page, n)]
    except PyPdfError as error:
        raise ValueError("We can't read this PDF. It may be damaged or locked.") from error
    if not lines:
        raise ValueError("We can't find any text in this PDF. It may be a scan.")
    return lines


def _lines_of(page: PageObject, number: int) -> list[Line]:
    # The size and weight of the letters are only known while pypdf reads the page.
    pieces: list[tuple[str, float, bool]] = []

    def collect(text: str, outer: list[float], inner: list[float], font: Any, size: float) -> None:
        scale = hypot(inner[2], inner[3]) * hypot(outer[2], outer[3])
        name = str(font.get("/BaseFont", "")) if font else ""
        pieces.append((text, round(size * scale, 1), "bold" in name.lower()))

    page.extract_text(visitor_text=collect)
    lines: list[Line] = []
    current: list[tuple[str, float, bool]] = []
    for text, size, bold in [*pieces, ("\n", 0, False)]:
        first, *rest = text.split("\n")
        current.append((first, size, bold))
        for part in rest:
            whole = "".join(piece[0] for piece in current).strip()
            if not LOOSE_MARK.fullmatch(whole):
                _, size_of_most, _ = max(current, key=lambda piece: len(piece[0]))
                all_bold = all(piece[2] for piece in current if piece[0].strip())
                for cut in wrap(whole, MAX_SECTION):
                    lines.append(Line(cut, number, size_of_most, all_bold))
            current = [(part, size, bold)]
    return lines


def _without_repeated_edges(lines: list[Line]) -> list[Line]:
    """Leaves out page headers and footers: the same first or last lines on most pages."""
    pages: dict[int, list[Line]] = {}
    for line in lines:
        pages.setdefault(line.page, []).append(line)
    seen = Counter(key for page in pages.values() for key in set().union(*map(_keys, _edges(page))))
    repeated = {key for key, times in seen.items() if times > max(1, len(pages) / 2)}
    kept = []
    for page in pages.values():
        edges = _edges(page)
        kept += [line for line in page if line not in edges or not _keys(line) & repeated]
    return kept or lines


def _edges(page: list[Line]) -> list[Line]:
    return page[:3] + page[-3:]


def _keys(line: Line) -> set[str]:
    """The line, and the line without its page number, so "Page 1 of 4" and "Page 2 of 4" match.

    Other numbers stay: two table rows that differ only by a number are not a footer.
    """
    places = re.finditer(rf"(?<![\d.]){line.page}(?![\d.])", line.text)
    return {line.text} | {line.text[: p.start()] + "#" + line.text[p.end() :] for p in places}


def _is_heading(line: Line, body: float) -> bool:
    larger = line.size > body * 1.1
    return len(line.text) <= 200 and (
        larger or (line.bold and NUMBERED.fullmatch(line.text) is not None)
    )


def _continues(above: Line, line: Line) -> bool:
    """A long heading can take two lines."""
    return (line.page, line.size) == (above.page, above.size) and not NUMBERED.fullmatch(line.text)


def _make_sections(heading: list[Line], under: list[Line]) -> list[TextSection]:
    title = " ".join(line.text for line in heading)
    numbered = NUMBERED.fullmatch(title)
    number, name = numbered.groups() if numbered else (None, title)
    sections = []
    for part in _parts(under, each_page=not heading):
        page = part[0].page if sections or not heading else heading[0].page
        text = "\n".join(line.text for line in part)
        sections.append(TextSection(number, name[:300] or f"Page {page}", page, text))
    return sections


def _parts(lines: list[Line], each_page: bool) -> list[list[Line]]:
    parts: list[list[Line]] = []
    length = 0
    for line in lines:
        length += len(line.text) + 1
        new_page = each_page and parts and parts[-1][-1].page != line.page
        if not parts or new_page or length > MAX_SECTION:
            parts.append([])
            length = len(line.text) + 1
        parts[-1].append(line)
    return parts
