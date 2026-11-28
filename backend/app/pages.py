"""Combine several page images/files into one paper.

* Put pages in question order. Phone photos often arrive out of order (the
  last page photographed first), which glues the last question onto the
  header of page 1.
* Drop questions read twice because two photos overlap (the bottom of one
  photo repeated at the top of the next).
"""

from __future__ import annotations

import re

from .splitter import END_MARK, ParsedQuestion, normalize_text

_Q_START = re.compile(r"^\s*(?:Q(?:ues(?:tion)?)?\s*\.?\s*)?(\d{1,2})\s*[\.\)]\s*\S", re.IGNORECASE | re.MULTILINE)


def _first_question(text: str) -> int | None:
    m = _Q_START.search(text)
    return int(m.group(1)) if m else None


def order_pages(texts: list[str]) -> tuple[list[str], bool]:
    """Return the pages in reading order, and whether the order changed."""
    if len(texts) < 2:
        return texts, False
    info = []
    for i, t in enumerate(texts):
        norm = normalize_text(t)
        end_at = norm.find(END_MARK)
        # The paper's last page: it ends with "End of Question Paper" and no
        # question starts after that line.
        is_last = end_at >= 0 and _first_question(norm[end_at:]) is None
        info.append({"i": i, "first": _first_question(norm), "last": is_last})

    if all(p["first"] is not None for p in info):
        ordered = sorted(info, key=lambda p: (p["last"], p["first"], p["i"]))
    else:
        # Some pages are pure continuations; only move the final page to the end.
        ordered = [p for p in info if not p["last"]] + [p for p in info if p["last"]]
    order = [p["i"] for p in ordered]
    return [texts[i] for i in order], order != list(range(len(texts)))


def _shingles(text: str) -> set[str]:
    letters = re.sub(r"[^a-z0-9]", "", text.lower())
    return {letters[i : i + 3] for i in range(max(0, len(letters) - 2))}


def similarity(a: str, b: str) -> float:
    """Character-trigram overlap. Works even when OCR dropped spaces or letters."""
    sa, sb = _shingles(a), _shingles(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def drop_overlap_duplicates(questions: list[ParsedQuestion]) -> tuple[list[ParsedQuestion], int]:
    """Remove a question read twice (same number, near-identical text).
    Keeps the longer reading, which is usually the complete one."""
    kept: list[ParsedQuestion] = []
    dropped = 0
    for q in questions:
        twin = next(
            (k for k in kept if k.number == q.number and similarity(k.text, q.text) >= 0.4),
            None,
        )
        if twin is None:
            kept.append(q)
            continue
        dropped += 1
        if len(q.text) > len(twin.text):
            if q.marks is None:
                q.marks = twin.marks
            kept[kept.index(twin)] = q
        elif twin.marks is None:
            twin.marks = q.marks
    return kept, dropped
