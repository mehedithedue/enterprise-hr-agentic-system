"""Searches by meaning, by words and by metadata, and merges the results.

Only ever gets sections that the person may read, so nothing here can reveal a hidden policy. That
includes the statistics: how rare a word is gets counted in those sections only.
"""

import logging
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from itertools import groupby
from math import log
from uuid import UUID

from app.ai.rag.chunking.pdf_sections import POLICY_CODE
from app.ai.rag.embedding.index import PolicyIndex
from app.errors import AppError
from app.models import PolicyCategory

logger = logging.getLogger(__name__)  # `log` is the logarithm here

ENOUGH_WORDS = 0.5  # A match needs at least half of the words. Task 6.8 measures it.
RRF_K = 60  # The usual value. Larger means that first place counts for less.
SECTION_NUMBER = re.compile(r"\bsection\s+(\d+(?:\.\d+)*)", re.IGNORECASE)
NOT_A_NAME = {"policy", "procedure", "guide"}  # In many titles, so finding them says nothing.

MAX_CANDIDATES = 20  # From each search, before they are merged

# Words that are in every text, so finding them says nothing.
COMMON = frozenset(
    "a an and any are as at be by can do does for from has have how i if in is it many may much my "
    "no not of on or so than that the then there this to was we what when which who will with you "
    "your".split()
)


class SearchMode(StrEnum):
    HYBRID = "hybrid"
    SEMANTIC = "semantic"
    KEYWORD = "keyword"
    METADATA = "metadata"


@dataclass(frozen=True)
class Candidate:
    """A section that the person may read."""

    section_id: UUID
    policy_id: UUID
    title: str
    code: str | None
    category: str
    number: str | None
    heading: str
    text: str


Ranked = list[tuple[Candidate, int]]  # Best first. Equally good ones share a rank.


@dataclass(frozen=True)
class Merged:
    candidate: Candidate
    score: float
    found_by: tuple[str, ...]


@dataclass(frozen=True)
class SearchResult:
    hits: list[Merged]
    limited: bool = False  # Search by meaning was down, so something may be missing
    embedding_model: str | None = None  # None when search by meaning wasn't used


class BM25:
    """The classic word score. A rare word counts more, and so does a word in a short text."""

    def __init__(self, texts: Sequence[list[str]], k1: float = 1.5, b: float = 0.75) -> None:
        self._counts = [Counter(words) for words in texts]
        self._lengths = [len(words) for words in texts]
        self._average = sum(self._lengths) / len(texts) if texts else 0
        self._texts_with = Counter(word for counts in self._counts for word in counts)
        self._k1 = k1
        self._b = b

    def score(self, wanted: set[str], text: int) -> float:
        counts, total = self._counts[text], 0.0
        for word in wanted & counts.keys():
            having = self._texts_with[word]
            rarity = log(1 + (len(self._counts) - having + 0.5) / (having + 0.5))
            length = 1 - self._b + self._b * self._lengths[text] / self._average
            total += rarity * counts[word] * (self._k1 + 1) / (counts[word] + self._k1 * length)
        return total


def hybrid_search(
    question: str, candidates: Sequence[Candidate], index: PolicyIndex, mode: SearchMode, limit: int
) -> SearchResult:
    """The candidates that fit the question, best first. Asks the model, so it can be slow.

    When search by meaning is down, hybrid goes on with the other two and says so.
    """
    # A policy ID in the question narrows the search to that policy. One that is hidden is never a
    # candidate, so it finds nothing, just like one that doesn't exist. Searching the other policies
    # would give text that looks like an answer about this one.
    if POLICY_CODE.search(question.upper()):
        named = named_policies(question, candidates)
        candidates = [c for c in candidates if c.policy_id in named]
        if not candidates:
            return SearchResult([])
    results: dict[str, Ranked] = {}
    limited = False
    model = None
    if mode in (SearchMode.SEMANTIC, SearchMode.HYBRID):
        try:
            results["semantic"], model = by_meaning(question, candidates, index)
        except AppError:
            if mode is SearchMode.SEMANTIC:
                raise
            logger.warning("Search by meaning is down, so only words and metadata are used")
            limited = True
    if mode in (SearchMode.KEYWORD, SearchMode.HYBRID):
        results["keyword"] = by_keywords(question, candidates)
    if mode in (SearchMode.METADATA, SearchMode.HYBRID):
        results["metadata"] = by_metadata(question, candidates)
    found = merge({search: ranked[:MAX_CANDIDATES] for search, ranked in results.items()})
    exact = exact_sections(question, candidates)
    found.sort(key=lambda hit: hit.candidate not in exact)  # Keeps the order otherwise
    return SearchResult(found[:limit], limited, model)


def by_meaning(
    question: str, candidates: Sequence[Candidate], index: PolicyIndex
) -> tuple[Ranked, str]:
    """Also gives the name of the model that compared them."""
    policies = list({candidate.policy_id for candidate in candidates})
    sections = {candidate.section_id: candidate for candidate in candidates}
    closest = index.search(question, policies, MAX_CANDIDATES)
    known = [sections[section_id] for section_id in closest.section_ids if section_id in sections]
    return [(candidate, rank) for rank, candidate in enumerate(known, start=1)], closest.model


def by_keywords(question: str, candidates: Sequence[Candidate]) -> Ranked:
    wanted = set(words_of(question))
    texts = [words_of(f"{c.title}\n{c.heading}\n{c.text}") for c in candidates]
    bm25 = BM25(texts)
    return _rank(
        (candidate, bm25.score(wanted, place))
        for place, candidate in enumerate(candidates)
        if wanted and len(wanted & set(texts[place])) / len(wanted) >= ENOUGH_WORDS
    )


def by_metadata(question: str, candidates: Sequence[Candidate]) -> Ranked:
    """Finds a heading, a title or a policy ID that is in the question."""
    asked = set(words_of(question))
    named = named_policies(question, candidates)
    scores = []
    for candidate in candidates:
        score = 2.0 * (candidate.policy_id in named)
        score += 2 * _share(candidate.heading, asked)
        score += _names(candidate.title, asked)
        if score:
            # Only a bonus, because alone it would match whole policies.
            score += 0.5 * _is_about(candidate.category, asked)
        scores.append((candidate, score))
    return _rank(scores)


def named_policies(question: str, candidates: Sequence[Candidate]) -> set[UUID]:
    """The policies whose ID is in the question, such as HR-LEAVE-001."""
    codes = set(POLICY_CODE.findall(question.upper()))
    return {c.policy_id for c in candidates if c.code in codes}


def exact_sections(question: str, candidates: Sequence[Candidate]) -> list[Candidate]:
    """What "section 4 of the sick leave policy" points to. "Section 4" alone points nowhere."""
    numbers = set(SECTION_NUMBER.findall(question))
    named = named_policies(question, candidates)
    asked = set(words_of(question))
    return [
        c
        for c in candidates
        if c.number in numbers and (c.policy_id in named or _names(c.title, asked))
    ]


def merge(results: Mapping[str, Ranked]) -> list[Merged]:
    """Reciprocal rank fusion: adds 1 / (60 + rank) for each search that found a section.

    It uses only the ranks, because the scores of different searches can't be compared.
    """
    scores: Counter[Candidate] = Counter()
    found_by: dict[Candidate, tuple[str, ...]] = {}
    for search, ranked in results.items():
        for candidate, rank in ranked:
            scores[candidate] += 1 / (RRF_K + rank)
            found_by[candidate] = (*found_by.get(candidate, ()), search)
    return [Merged(c, round(score, 5), found_by[c]) for c, score in scores.most_common()]


def _rank(scored) -> Ranked:
    best_first = sorted((item for item in scored if item[1] > 0), key=lambda i: i[1], reverse=True)
    ranked: Ranked = []
    for _, equal in groupby(best_first, key=lambda item: item[1]):
        rank = len(ranked) + 1
        ranked += [(candidate, rank) for candidate, _ in equal]
    return ranked


def _share(name: str, asked: set[str]) -> float:
    """How much of a heading was said, or 0 when it is less than half."""
    words = set(words_of(name))
    share = len(words & asked) / len(words) if words else 0
    return share if share > 0.5 else 0


def _names(title: str, asked: set[str]) -> bool:
    words = set(words_of(title)) - NOT_A_NAME
    return bool(words) and words <= asked


def _is_about(category: str, asked: set[str]) -> bool:
    """ "Other" is where the rest goes, so that word in a question doesn't mean the category."""
    return category != PolicyCategory.OTHER and set(words_of(category)) <= asked


def words_of(text: str) -> list[str]:
    """The words that say something, in order. "Days" and "day" become the same word."""
    words = re.findall(r"\w+", re.sub(r"['’]s\b", "", text.lower()))  # "Company's" is "company"
    return [_singular(word) for word in words if word not in COMMON]


def _singular(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word
