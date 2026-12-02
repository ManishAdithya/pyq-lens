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


# ---------------------------------------------------------------- batches
#
# A pile of photos can hold several papers (a mid-term and two end-sems, each
# photographed page by page, plus repeat shots). scan_batch() works out which
# photo belongs to which paper so the user only has to check, not sort.

_HEADER_HINTS = re.compile(
    r"examination|roll\s*no|maximum\s*mar|max\.?\s*marks|duration|academic\s*year|instructions?\s*:|semester",
    re.IGNORECASE,
)
_EXAM_KINDS = [
    ("Mid-Term", re.compile(r"mid[\s-]*term|mid[\s-]*sem|internal|periodical|sessional|\bcat\s*-?\s*[12]\b", re.I)),
    ("End-Sem", re.compile(r"end[\s-]*sem|end\s*term|semester\s*end|final\s*exam|university\s*exam|degree\s*exam", re.I)),
    ("Supplementary", re.compile(r"supplementary|re-?exam|arrear|backlog", re.I)),
    ("Quiz", re.compile(r"\bquiz\b", re.I)),
]
_ACAD_YEAR = re.compile(r"(20\d{2})\s*[-–/]\s*(20\d{2}|\d{2})\b")
_SEMESTER = re.compile(r"semester\s*[-:]?\s*(\d{1,2}|[ivx]{1,4})\b", re.I)
_SEMESTER_WORD = re.compile(r"\b(first|second|third|fourth|fifth|sixth|seventh|eighth)\s+semester", re.I)
_ORDINALS = {w: i + 1 for i, w in enumerate("first second third fourth fifth sixth seventh eighth".split())}
_MAX_MARKS = re.compile(r"max(?:imum)?\.?\s*(?:marks?)?\s*[:\-–=]?\s*(\d{2,3})", re.I)
_MONTH_YEAR = re.compile(
    r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*[-,]?\s*(20\d{2})\b", re.I
)
_ROMAN_VALUES = {"i": 1, "v": 5, "x": 10}
_Q_STYLE = re.compile(r"^Q\s?\d{1,2}\s?[\.\):]", re.MULTILINE)
_PLAIN_STYLE = re.compile(r"^\d{1,2}\s?[\./]\s", re.MULTILINE)
_CO_SPACED = re.compile(r"\bCO\s+\d")
_CO_TIGHT = re.compile(r"\bCO\d")
_PAGE_OF = re.compile(r"page\s*(\d{1,2})\s*of\s*(\d{1,2})", re.IGNORECASE)


def _roman(s: str) -> int:
    total, prev = 0, 0
    for ch in reversed(s.lower()):
        v = _ROMAN_VALUES.get(ch, 0)
        total = total - v if v < prev else total + v
        prev = max(prev, v)
    return total


def page_info(text: str) -> dict:
    """What a single page tells us: is it a paper's first page (has the exam
    header), what exam/year it is, and which question numbers it holds."""
    from .splitter import split_questions

    norm = normalize_text(text)
    head = "\n".join(norm.splitlines()[:18])
    is_header = len(set(m.lower() for m in _HEADER_HINTS.findall(head))) >= 2

    info: dict = {"is_header": is_header, "exam": "", "semester": None, "academic_year": "", "year": None, "label": "", "max_marks": None}
    if is_header:
        info["exam"] = next((name for name, rx in _EXAM_KINDS if rx.search(head)), "Exam")
        sem = _SEMESTER.search(head)
        word = _SEMESTER_WORD.search(head)
        if sem:
            raw = sem.group(1)
            info["semester"] = int(raw) if raw.isdigit() else _roman(raw)
        elif word:
            info["semester"] = _ORDINALS[word.group(1).lower()]
        mx = _MAX_MARKS.search(head)
        info["max_marks"] = int(mx.group(1)) if mx and 10 <= int(mx.group(1)) <= 200 else None
        my = _MONTH_YEAR.search(head)
        ay = _ACAD_YEAR.search(head)
        if ay:
            a = int(ay.group(1))
            b = int(ay.group(2)) if len(ay.group(2)) == 4 else 2000 + int(ay.group(2))
            info["academic_year"] = f"{a}-{str(b)[2:]}"
        if my:
            info["year"] = int(my.group(2))
        elif ay:
            # Odd semesters are examined at the end of the first calendar year
            # (Nov/Dec), even semesters in the second (Apr/May).
            odd = info["semester"] is not None and info["semester"] % 2 == 1
            info["year"] = a if odd else b
        parts = [info["exam"]]
        if info["semester"]:
            parts.append(f"Sem {info['semester']}")
        if info["academic_year"]:
            parts.append(info["academic_year"])
        elif info["year"]:
            parts.append(str(info["year"]))
        info["label"] = " ".join(parts)

    page_qs = split_questions(text, infer=False)
    nums = [int(re.match(r"\d+", q.number).group()) for q in page_qs if re.match(r"\d+", q.number)]
    info["marks"] = sum(q.marks or 0 for q in page_qs)
    info["first_q"] = _first_question(norm)
    info["last_q"] = max(nums) if nums else info["first_q"]

    # Typesetting fingerprint: papers differ in small, consistent ways that
    # survive OCR - "Q3." vs "3.", "[CO 3]" vs "[CO3]", "Page 2 of 3".
    q_lines, plain_lines = len(_Q_STYLE.findall(norm)), len(_PLAIN_STYLE.findall(norm))
    info["q_style"] = "Q" if q_lines > plain_lines else "plain" if plain_lines > q_lines else None
    spaced, tight = len(_CO_SPACED.findall(norm)), len(_CO_TIGHT.findall(norm))
    info["co_spaced"] = True if spaced > tight else False if tight > spaced else None
    po = _PAGE_OF.search(norm)
    info["page_of"] = [int(po.group(1)), int(po.group(2))] if po else None
    info["ends"] = END_MARK in norm
    return info


def _fit(page: dict, group: dict) -> float:
    """How well a continuation page fits after a paper's pages so far."""
    score = 0.0
    if group["ended"]:
        score -= 6  # the paper already reached "End of Question Paper"
    if page["first_q"] is not None:
        if page["first_q"] <= 2 and group["last"] >= 3:
            score -= 10  # numbering starts again: this is another paper
        elif page["first_q"] <= group["last"]:
            score -= 4  # its numbering would go backwards
        elif page["first_q"] == group["last"] + 1:
            score += 4
        else:
            score += max(-2.0, 2 - (page["first_q"] - group["last"] - 1))
    for key in ("q_style", "co_spaced"):
        if page[key] is not None and group[key] is not None:
            score += 2 if page[key] == group[key] else -3
    if page["page_of"] and group["total"]:
        score += 1 if page["page_of"][1] == group["total"] else -4
    if group["max"] and page["marks"] and group["marks"] + page["marks"] > group["max"] * 1.05:
        score -= 6  # would take the paper past its printed maximum marks
    return score


def _reads_in_order(infos: list[dict]) -> bool:
    """Do these PDF pages read in order: every page either starts an exam
    (a header, or numbering back at 1-2) or carries the numbering on?"""
    last = 0
    for n, p in enumerate(infos):
        q = p["first_q"]
        if p["is_header"]:
            last = p["last_q"] or 0
        elif q is None:
            continue
        elif n == 0 and q > 2:
            return False  # starts in the middle of a paper
        elif q > last or (q <= 2 and last >= 3):
            last = max(q, p["last_q"] or q) if q > last else (p["last_q"] or q)
        else:
            return False
    return True


def split_pdf(infos: list[dict]) -> list[list[int]]:
    """Cut the pages of one in-order PDF into exam papers, keeping their order.

    A new paper starts at a page with an exam header, or where the question
    numbers start again from 1 or 2 (a paper whose header was not read); the
    first page of a paper found by numbering alone is marked "guessed".
    Returns lists of positions in `infos`.
    """
    groups: list[list[int]] = []
    last = 0
    ended = False
    for n, p in enumerate(infos):
        restart = p["first_q"] is not None and p["first_q"] <= 2 and last >= 3
        if not groups or (p["is_header"] and (last or ended)) or restart or (ended and p["first_q"] is not None):
            if groups and not p["is_header"]:
                p["guessed"] = True
            groups.append([n])
            last, ended = 0, False
        else:
            groups[-1].append(n)
        last = max(last, p["last_q"] or 0)
        ended = ended or p["ends"]
    return groups


def _new_group(p: dict) -> dict:
    return {
        "label": p["label"], "year": p["year"], "pages": [p["index"]],
        "last": p["last_q"] or 0, "ended": p["ends"], "q_style": p["q_style"],
        "co_spaced": p["co_spaced"], "total": p["page_of"][1] if p["page_of"] else None,
        "max": p["max_marks"], "marks": p["marks"],
    }


def group_pages(texts: list[str], sources: list[str | None] | None = None) -> dict:
    """Suggest how a batch of page texts splits into papers.

    `sources` names the PDF each page came from (None for a photo). A PDF
    whose pages read in order (each page continues the numbering or starts a
    new exam) is cut where each exam begins and keeps its page order. Photos,
    and PDFs whose pages are jumbled (scanner apps save a pile of photos in
    any order), are matched up: a page with an exam header starts a paper, a
    page whose numbering starts again at question 1 starts one too (its header
    was not read), and every other page joins the paper whose numbering it
    continues.

    Returns {"pages": [info...], "groups": [{label, year, pages: [index...]}]}.
    Each page info gets "duplicate_of" (index or None) and "guessed" (True
    when its paper was a guess the user should check).
    """
    sources = list(sources or []) + [None] * max(0, len(texts) - len(sources or []))
    pages = [page_info(t) | {"index": i, "duplicate_of": None, "guessed": False} for i, t in enumerate(texts)]

    # PDFs that read in order are cut at each new exam and kept as they are.
    fixed: list[dict] = []
    in_order: set[int] = set()
    for src in dict.fromkeys(s for s in sources[: len(texts)] if s):
        idx = [i for i, s in enumerate(sources[: len(texts)]) if s == src]
        infos = [pages[i] for i in idx]
        if not _reads_in_order(infos):
            continue
        in_order.update(idx)
        for part in split_pdf(infos):
            head = next((infos[n] for n in part if infos[n]["is_header"]), None)
            fixed.append({"label": head["label"] if head else "", "year": head["year"] if head else None, "pages": [idx[n] for n in part]})

    # Repeat shots of the same page: keep the shot that read best (most
    # questions, then most text), mark the others as its duplicates.
    def quality(i: int) -> tuple[int, int]:
        from .splitter import split_questions

        return (len(split_questions(texts[i], infer=False)), len(texts[i]))

    kept: list[int] = []
    for i in sorted((i for i in range(len(texts)) if i not in in_order), key=quality, reverse=True):
        twin = next((k for k in kept if similarity(texts[i], texts[k]) >= 0.55), None)
        if twin is None:
            kept.append(i)
        else:
            pages[i]["duplicate_of"] = twin

    live = [p for p in pages if p["duplicate_of"] is None and p["index"] not in in_order]
    starts = [p for p in live if p["is_header"]]
    if not starts:
        # No header read at all: the first page that holds question 1 starts a paper.
        first = next((p for p in live if p["first_q"] == 1), None)
        starts = [first] if first else []
    if not live:
        groups = []
    elif not starts:
        groups = [{"label": "", "year": None, "pages": [p["index"] for p in live]}]
    else:
        groups = [_new_group(h) for h in starts]
        rest = [p for p in live if p not in starts]
        # Place the most certain page first, then re-score: each placement
        # moves a paper's "last question" on, which informs the next choice.
        while rest:
            best = None
            for p in rest:
                scores = sorted(((_fit(p, g), n) for n, g in enumerate(groups)), reverse=True)
                margin = scores[0][0] - (scores[1][0] if len(scores) > 1 else -10)
                key = (scores[0][0], margin, -(p["first_q"] or 99))
                if best is None or key > best[0]:
                    best = (key, p, groups[scores[0][1]], margin)
            (top, _, _), p, g, margin = best
            rest.remove(p)
            if top < 0 and p["first_q"] in (1, 2):
                # Fits nowhere and starts at question 1: a paper whose header was missed.
                p["guessed"] = True
                groups.append(_new_group(p) | {"label": "", "year": None})
                continue
            p["guessed"] = top < 3 or margin < 3
            g["pages"].append(p["index"])
            g["last"] = max(g["last"], p["last_q"] or 0)
            g["ended"] = g["ended"] or p["ends"]
            g["marks"] += p["marks"]
            for key in ("q_style", "co_spaced"):
                g[key] = g[key] if g[key] is not None else p[key]
            if g["total"] is None and p["page_of"]:
                g["total"] = p["page_of"][1]
        for g in groups:
            for key in ("last", "ended", "q_style", "co_spaced", "total", "max", "marks"):
                g.pop(key, None)

    # Header page first, then by question number, then by upload / page order.
    for g in groups:
        g["pages"].sort(key=lambda i: (not pages[i]["is_header"], pages[i]["first_q"] is None, pages[i]["first_q"] or 0, i))
    groups += fixed
    groups.sort(key=lambda g: min(g["pages"]))
    return {"pages": pages, "groups": groups}
