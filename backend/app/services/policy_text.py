import re
from io import BytesIO

from pypdf import PdfReader
from pypdf.errors import PyPdfError

# Words that are in every text, so finding them says nothing.
COMMON = frozenset(
    "a an and any are as at be by can do does for from has have how i if in is it many may much my "
    "no not of on or so than that the then there this to was we what when which who will with you "
    "your".split()
)


def read_pages(pdf: bytes) -> list[str]:
    """The text of each page. Raises ValueError, with words for the person, if there is none."""
    if not pdf.startswith(b"%PDF-"):
        raise ValueError("This file isn't a PDF.")
    try:
        pages = [page.extract_text().strip() for page in PdfReader(BytesIO(pdf)).pages]
    except PyPdfError as error:
        raise ValueError("We can't read this PDF. It may be damaged or locked.") from error
    if not any(pages):
        raise ValueError("We can't find any text in this PDF. It may be a scan.")
    return pages


def words_in(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower())) - COMMON


def share_found(wanted: set[str], text: str) -> float:
    """How many of the wanted words the text has, from 0 to 1. "day" also finds "days"."""
    if not wanted:
        return 0
    present = words_in(text)
    found = sum(any(p == w or (len(w) > 2 and p.startswith(w)) for p in present) for w in wanted)
    return round(found / len(wanted), 2)
