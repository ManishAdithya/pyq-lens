"""Split the raw text of a question paper into individual questions.

Handles the numbering styles seen in most university papers:

    Q1. / Q.1 / Question 1: / 1. / 1)          main questions
    a) / (a) / a.  and  1(a) / 1. a) / 1a)     sub-parts
    (i) / ii)                                  sub-sub-parts (kept inside their sub-part,
                                               or treated as sub-parts when there are no letters)
    PART A / SECTION B / MODULE 3              sections
    [10] / (5 Marks) / 10M / (5+5) / CO2 L3    marks and outcome codes at the end

Everything before the first question (university name, instructions, time,
max marks) is dropped. The parser is heuristic: every paper can be checked
and corrected in the app after upload.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

ROMANS = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x"]


@dataclass
class ParsedQuestion:
    number: str
    text: str
    context: str = ""
    marks: float | None = None
    section: str = ""


# ---------------------------------------------------------------- patterns

_MAIN_Q = re.compile(
    r"^(?:Q(?:ues(?:tion)?)?|Ques)\s*[\.\-:]?\s*(?:No\.?\s*)?(\d{1,2})\s*(?:[\.\):\-](?!\d))?\s*(.*)$",
    re.IGNORECASE,
)
_MAIN_NUM = re.compile(r"^(\d{1,2})\s*(?:\.(?!\d)|\))\s*(.*)$")
# Accepted only when the number is the next one in sequence (they look like
# data or sub-parts otherwise): "(1) Explain", "1: Explain", "1 Explain".
_MAIN_LOOSE = [
    re.compile(r"^\((\d{1,2})\)\s*([A-Z].*)$"),
    re.compile(r"^(\d{1,2})\s*:\s*([A-Za-z].*)$"),
    # "1 Explain ...", and "5 A gas undergoes ..." (a one-letter first word).
    re.compile(r"^(\d{1,2})\s+([A-Z](?:[a-z]|\s+[a-z]).*)$"),
]
# Grammar productions and formulas: "S -> aA | bB", "A → ε", "δ(q0, a)".
# A production: a short symbol, then an arrow, at the start of the line
# ("S -> aA | bB", "(1) S → AaAb", "VP → V NP"); not "SysTick->CTRL" mid-sentence.
_FORMULA = re.compile(r"^(?:\(?\d{1,2}\)?\s*)?[A-Z][A-Za-z0-9'_]{0,3}\s*(?:->|→|⇒|::=)")
_ARROW = re.compile(r"->|→|⇒|::=")
# A line that opens with a real question number still starts that question,
# even if it also contains an arrow ("Q1. Consider ... digit -> [0-9]").
_STARTS_QUESTION = re.compile(r"^(?:Q\s?\d{1,2}|\d{1,2}\s*[\.:]|\d{1,2}\)\s*[A-Z])")
_LOST_NUMBER = re.compile(r"^[\.\-~,'`•]+\s*(?=[A-Z][a-z])")
_END_WORDS = re.compile(r"^[-=*_\s]*end\s*of\s*(?:the\s*)?(?:question\s*)?paper", re.IGNORECASE)
# OCR reads part letters as look-alike digits: "6." for "b.", "0." for "o.".
_DIGIT_AS_LETTER = {"6": "b", "8": "b", "0": "d", "9": "g"}
_NEXT_LETTER = {c: chr(ord(c) + 1) for c in "abcdefg"}
_COMBO = re.compile(
    r"^(?:Q(?:ues(?:tion)?)?\s*[\.\-:]?\s*)?(\d{1,2})\s*[\.\-]?\s*(?:\(([a-h])\)|([a-h])[\)\.])\s*(.*)$",
    re.IGNORECASE,
)
_SUB = re.compile(r"^(?:\(([a-hA-H])\)|([a-h])\s*[\)\.])\s*(.*)$")
_ROMAN = re.compile(r"^\(?(x|ix|viii|vii|vi|v|iv|iii|ii|i)\s*[\)\.]\s*(.*)$")
_LONE_INT = re.compile(r"^(\d{1,2})$")
_SECTION = re.compile(
    r"^(part|section|module|unit)\s*[-–:]?\s*([a-z]|[ivx]+|\d+)\b(.*)$", re.IGNORECASE
)
_OR = re.compile(r"^[\(\[\-–\s]*or[\)\]\-–\s]*$", re.IGNORECASE)

_NOISE = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"^page\s*\d+(\s*of\s*\d+)?$",
        r"^p\.?\s*t\.?\s*o\.?$",
        r"^\**\s*(roll|reg(istration)?|register|enrol(l)?ment|hall\s*ticket)\s*(no|number)\b.*",
        r"^(time|duration)\s*[:\-]",
        r"^(max(imum)?|total)\.?\s*marks?\b.*",
        r"^(note|instructions?)\s*[:\-]",
        r"^(answer|attempt)\s+(any|all)\b.*",
        r"^all\s+questions\s+carry\b.*",
        # Bloom-level legend printed under marks summary tables.
        r"^\W*B\w?L\W*1\W*-?\s*remember\b.*",
        r".*\bremember\b.*\bunderstand\b.*\bapply\b.*",
        r"^[-=*_\s]*end\s*of\s*(?:the\s*)?(?:question\s*)?paper\b.*",
        r"^[\*\-_=#~\s]{3,}$",
        r"^(question\s*paper\s*code|q\.?\s*p\.?\s*code|subject\s*code|course\s*code)\b.*",
        r"^\d{1,2}\s*[x×\*]\s*\d{1,2}\s*=\s*\d{1,3}.*$",
        r"^\(?\s*\d{1,2}\s*[x×\*]\s*\d{1,2}\s*=\s*\d{1,3}\s*(marks?)?\s*\)?$",
        # Common instruction lines that are sometimes numbered.
        r"^(\d{1,2}[\.\)]\s*)?(figures|numbers)\s+(to|in)\s+the\s+right\b.*",
        r"^(\d{1,2}[\.\)]\s*)?(assume|make)\s+suitable\s+data\b.*",
        r"^(\d{1,2}[\.\)]\s*)?(draw\s+)?neat\s+(diagrams?|sketch(es)?)\s+(must|should|wherever|where)\b.*",
        r"^(\d{1,2}[\.\)]\s*)?use\s+of\s+.*\b(calculator|tables?|charts?)\b.*\b(is|are)\s+(permitted|allowed|not)\b.*",
        r"^(\d{1,2}[\.\)]\s*)?(all\s+)?(parts|sub-?parts)\s+of\s+a\s+question\b.*",
    )
]

# Trailing tokens: outcome codes (CO2, BL3, L4, K2, PO1) and marks.
_TRAIL_CODE = re.compile(r"[\[\(]?\s*\b(?:CO|C\.O\.|BTL|BL|L|K|PO|PSO)\s*-?\s*\d+\b\s*[\]\)]?[\s,;/|]*$", re.IGNORECASE)
_TRAIL_CODES_NUM = re.compile(
    r"(?:[\[\(]?\s*\b(?:CO|C\.O\.|BTL|BL|L|K|PO|PSO)\s*[-.]?\s*\d+\b\s*[\]\)]?[\s,;/|]*)+[\[\(]?\s*(\d{1,2})\s*(?:m|marks?)?\s*[\]\)]?\s*$",
    re.IGNORECASE,
)
_TRAIL_SUM = re.compile(r"[\[\(]\s*(\d{1,2}(?:\.\d)?)\s*\+\s*(\d{1,2}(?:\.\d)?)(?:\s*\+\s*(\d{1,2}(?:\.\d)?))?\s*(?:marks?|m)?\s*[\]\)]\s*$", re.IGNORECASE)
_TRAIL_BRACKET = re.compile(r"[\[\(]\s*(\d{1,2}(?:\.\d)?)\s*(?:marks?|mks?|m)?\s*[\]\)]\s*$", re.IGNORECASE)
_TRAIL_WORD = re.compile(r"(?<![\w.])(\d{1,2}(?:\.\d)?)\s*(?:marks?|mks?|M)\s*\.?\s*$")
_TRAIL_BARE = re.compile(r"(?<=[\.\?\):;])\s+(\d{1,2})\s*$")
# A bracketed marks tag anywhere, with any outcome-code tags next to it.
_INLINE_TAGS = re.compile(
    r"(?:\[\s*(?:CO|BTL|BL|L|K)\s*[-.]?\s*\d+\s*\]\s*)*\[\s*(\d{1,2}(?:\.\d)?(?:\s*\+\s*\d{1,2}(?:\.\d)?)*)\s*marks?\s*\](?:\s*\[\s*(?:CO|BTL|BL|L|K)\s*[-.]?\s*\d+\s*\])*",
    re.IGNORECASE,
)

_TRANSLATE = str.maketrans(
    {
        "–": "-", "—": "-", "‘": "'", "’": "'", "“": '"', "”": '"',
        " ": " ", "": " ", "•": " ", "●": " ", "▪": " ", "\t": " ",
    }
)


# ----------------------------------------------------------------- helpers


END_MARK = "<<END OF PAPER>>"
_FIG_MARKER = re.compile(r"\[\[FIG ([0-9a-f]{12})\]\]")

# "--End of Question Paper--", tolerant of OCR damage ("--Endof Ouestion P a per--").
_END_OF_PAPER = re.compile(
    r"[-=*_]{1,}\s*e\s*n\s*d\s*o\s*f\s*(?:the\s*)?[qo0]\s*u\s*e\s*s\s*t\s*i\s*o\s*n[^-=*_\n]{0,25}[-=*_]{1,}",
    re.IGNORECASE,
)
# "Q3." in the middle of a line: OCR sometimes glues a question to the header
# line before it ("Roll No. H3 Q1.Write a short note ...").
_MIDLINE_Q = re.compile(r"(?<=\S)[ \t]*(?=Q\s?\.?\s?\d{1,2}\s?[\.\):]\s?[A-Z])")
# OCR misreads "]" as "|" or ")" inside marks / outcome tags: "[5Marks|", "[CO3|", "[L2)]".
_BAD_TAG = re.compile(
    r"\[\s*(\d{1,2}\s*marks?|co\s*\d{1,2}|bl\s*\d|l\s*\d|k\s*\d)\s*[\|\)\}]+\]?", re.IGNORECASE
)


# Characters OCR confuses with digits, and the digits each could be.
_OCR_DIGIT_CHOICES = {
    "I": "1", "l": "1", "|": "1", "i": "1",
    "S": "58", "s": "58",  # "Qs." is Q5 or Q8 depending on the question before it
    "O": "0", "o": "0", "B": "8", "g": "9", "Z": "2", "z": "2",
}
# Question numbers OCR misread at the start of a line: "QI." -> Q1, "Qs." -> Q5
# or Q8, "Ql0." -> Q10, "06." -> Q6 (the Q read as a zero), "1/ a)" -> "1. a)".
_OCR_QNUM = re.compile(r"^(?:Q([0-9IlSsOoBgZzi|]{1,2})|0([1-9]))\s?([\.\):])")
_SLASH_NUM = re.compile(r"^(\d{1,2})\s*/\s*(?=[a-zA-Z(])")
_ANY_QNUM = re.compile(r"^\s*(?:Q\s?)?(\d{1,2})\s*[\.\)]")


def _readings(raw: str) -> list[int]:
    options = [""]
    for ch in raw:
        choices = ch if ch.isdigit() else _OCR_DIGIT_CHOICES.get(ch, "")
        if not choices:
            return []
        options = [o + c for o in options for c in choices]
    return [int(o) for o in options if int(o) > 0]


def _fix_question_numbers(text: str) -> str:
    """Repair misread question numbers line by line, using the previous
    question's number to settle ambiguous ones."""
    out, last = [], 0
    for line in text.split("\n"):
        line = _SLASH_NUM.sub(r"\1. ", line)
        m = _OCR_QNUM.match(line)
        if m:
            readings = _readings(m.group(1) or m.group(2))
            if readings:
                pick = next((r for r in readings if r == last + 1), None) or next(
                    (r for r in readings if r > last), readings[0]
                )
                line = f"Q{pick}{m.group(3)}{line[m.end():]}"
        n = _ANY_QNUM.match(line)
        if n:
            last = int(n.group(1))
        out.append(line)
    return "\n".join(out)


def normalize_text(text: str) -> str:
    """Repairs that make OCR output parse like a digital paper."""
    text = _fix_question_numbers(text)
    text = _END_OF_PAPER.sub(f"\n{END_MARK}\n", text)
    # Automata notation OCR loses: "e-moves" / "€-NFA" are epsilon.
    text = re.sub(r"(?<![A-Za-z])[e€](?=-(?:moves?|transitions?|closure|NFA|nfa|productions?)\b)", "ε", text)
    text = text.replace("€", "ε")
    # "{2}", "[12}", "{5 Marks]": OCR mixes up bracket shapes around marks.
    text = re.sub(r"[\{\[]\s*(\d{1,2}(?:\s*marks?)?)\s*[\}\]]", r"[\1]", text, flags=re.IGNORECASE)
    text = _BAD_TAG.sub(lambda m: f"[{m.group(1)}]", text)
    text = re.sub(r"\]\s*\|\s*\[", "][", text)  # "[5Marks]|[CO1]"
    # "[2+t-2 Marks]": in a marks sum OCR reads 1 as t/l/I and + as -.
    text = _MARKS_SUM.sub(_fix_marks_sum, text)
    # Bloom level written out: "[L3 - Apply]", "[L2 – Understand ]", OCR'd "[1.2 - Understand]".
    text = _LEVEL_WORD.sub(lambda m: f"[L{m.group(1)}]", text)
    return _MIDLINE_Q.sub("\n", text)


_MARKS_SUM = re.compile(r"\[\s*(\d[\d\s+tTlIi\-]*\d)\s*(marks?)\s*\]", re.IGNORECASE)
_LEVEL_WORD = re.compile(
    r"\[\s*(?:L|BL|K|[1lI]\.?)\s*(\d)\s*[-–:]\s*[A-Za-z]+\s*[\]\|1l]?(?=\s|$|\[)", re.IGNORECASE
)


def _fix_marks_sum(m: re.Match) -> str:
    inner = re.sub(r"\s+", "", m.group(1))
    if "+" not in inner and "-" not in inner and not re.search(r"\d[tTlIi]", inner):
        return m.group(0)
    inner = re.sub(r"[tTlIi]", "1", inner).replace("-", "+")
    inner = re.sub(r"\++", "+", inner)
    return f"[{inner} {m.group(2)}]"


def _clean_lines(text: str) -> list[str]:
    lines = []
    for raw in normalize_text(text).translate(_TRANSLATE).splitlines():
        line = re.sub(r"\s+", " ", raw).strip()
        if line:
            lines.append(line)
    return lines


def _is_noise(line: str) -> bool:
    return any(p.match(line) for p in _NOISE)


def extract_marks(text: str) -> tuple[str, float | None]:
    """Strip trailing marks / outcome codes from a question. Returns (text, marks)."""
    marks: float | None = None
    for _ in range(8):
        m = _TRAIL_CODES_NUM.search(text)
        if m and 0 < int(m.group(1)) <= 30:
            if marks is None:
                marks = float(m.group(1))
            text = text[: m.start()].rstrip()
            continue
        stripped = _TRAIL_CODE.sub("", text).rstrip()
        if stripped != text:
            text = stripped
            continue
        m = _TRAIL_SUM.search(text)
        if m:
            if marks is None:
                marks = float(sum(float(g) for g in m.groups() if g))
            text = text[: m.start()].rstrip()
            continue
        m = _TRAIL_BRACKET.search(text) or _TRAIL_WORD.search(text)
        if m:
            value = float(m.group(1))
            # "(2)" right after a word is often an equation / reference, but
            # anything up to 30 at the very end of a question is almost always marks.
            if 0 < value <= 30:
                if marks is None:
                    marks = value
                text = text[: m.start()].rstrip()
                continue
        m = _TRAIL_BARE.search(text)
        if m and 0 < int(m.group(1)) <= 30:
            if marks is None:
                marks = float(m.group(1))
            text = text[: m.start()].rstrip()
            continue
        break
    if marks is None:
        # OCR of a question that wraps onto two lines can put the marks column
        # in the middle: "... in an ARM Cortex- [5Marks][CO1][L2] M4 processor ...".
        m = _INLINE_TAGS.search(text)
        total = sum(float(x) for x in re.findall(r"\d+(?:\.\d)?", m.group(1))) if m else 0
        if m and 0 < total <= 30:
            marks = float(total)
            text = (text[: m.start()].rstrip() + " " + text[m.end():].lstrip()).strip()
    return text.strip(" -:;,|"), marks


# ------------------------------------------------------------------ parser


class _Parser:
    def __init__(self) -> None:
        self.out: list[ParsedQuestion] = []
        self.section = ""
        self.section_reset = False
        self.main_no: int | None = None
        self.main_start = 0
        self.terms: dict[int, list[float]] = {}  # out index -> "[a+b] marks" terms
        self.main_open = False
        self.stem: list[str] = []
        self.stem_marks: float | None = None
        self.had_subs = False
        self.letter_subs = False
        self.sub_label: str | None = None
        self.sub_lines: list[str] = []
        self.sub_marks: float | None = None
        # Table layout (see _table_lines): marks come from each row's cells.
        self.table = False
        self.units = 0  # questions + parts started, to see whether a line began one
        self.carry: float | None = None  # a row's marks that belong to the next part

    # -- emitting

    def _emit(self, number: str, lines: list[str], context: str, pending_marks: float | None) -> None:
        # Figure markers ride along at the end, out of the way of marks parsing.
        joined = " ".join(lines)
        figs = _FIG_MARKER.findall(joined)
        text, marks = extract_marks(_FIG_MARKER.sub(" ", joined))
        if figs:
            text = (text + " " + " ".join(f"[[FIG {f}]]" for f in figs)).strip()
        if marks is None or (self.table and pending_marks is not None):
            # In a table the Marks column is reliable; a number at the end of
            # the text there is more likely a stray tick or a value.
            marks = pending_marks
        if len(re.sub(r"[^A-Za-z]", "", _FIG_MARKER.sub("", text))) < 8:
            return
        terms = re.findall(r"\[\s*(\d{1,2}(?:\.\d)?(?:\s*\+\s*\d{1,2}(?:\.\d)?)+)\s*marks?", " ".join(lines), re.I)
        self.terms[len(self.out)] = [float(x) for x in re.findall(r"\d+(?:\.\d)?", terms[-1])] if terms else []
        self.out.append(ParsedQuestion(number, text, context, marks, self.section))

    def _stem_text(self) -> str:
        joined = " ".join(self.stem)
        figs = _FIG_MARKER.findall(joined)
        text = extract_marks(_FIG_MARKER.sub(" ", joined))[0]
        return (text + " " + " ".join(f"[[FIG {f}]]" for f in figs)).strip() if figs else text

    def _flush_sub(self) -> None:
        if self.sub_label is not None:
            self._emit(f"{self.main_no}({self.sub_label})", self.sub_lines, self._stem_text(), self.sub_marks)
        self.sub_label, self.sub_lines, self.sub_marks = None, [], None

    def _flush_main(self) -> None:
        self._flush_sub()
        if self.main_no is not None and not self.had_subs:
            self._emit(str(self.main_no), self.stem, "", self.stem_marks)
        elif self.main_no is not None:
            self._share_stem_marks()
        self.stem, self.stem_marks, self.had_subs, self.letter_subs = [], None, False, False
        self.main_open = False

    # -- events

    def _accept_main(self, n: int, explicit_q: bool) -> bool:
        if n < 1:
            return False
        if self.main_no is None or self.section_reset:
            return n <= 99

        # Numbers must move forward; small skips are fine (OR choices, missing pages).
        return self.main_no < n <= self.main_no + (6 if explicit_q else 3)

    def _share_stem_marks(self) -> None:
        """Marks printed once for the whole question ("[2+1+2 Marks]") go to its
        parts when the parts have none of their own."""
        parts = self.out[self.main_start:]
        if not parts:
            return
        # "[3+2 marks]" printed once after the last part covers all the parts.
        last_terms = self.terms.get(len(self.out) - 1, [])
        if (
            len(parts) > 1
            and len(last_terms) == len(parts)
            and all(q.marks is None for q in parts[:-1])
        ):
            for q, t in zip(parts, last_terms):
                q.marks = t
            return
        # "1 a) ... b) ... c) ... [6 Marks]": marks printed only after the last
        # part are the whole question's, so a) and b) get their share too.
        # (In a table every part has its own marks cell, so not there.)
        if (
            not self.table
            and len(parts) > 1
            and parts[-1].marks is not None
            and all(q.marks is None for q in parts[:-1])
        ):
            total = parts[-1].marks
            for q in parts:
                q.marks = round(total / len(parts), 2)
            return
        if any(q.marks is not None for q in parts):
            return
        stem = " ".join(self.stem)
        m = re.search(r"\[\s*(\d{1,2}(?:\.\d)?(?:\s*\+\s*\d{1,2}(?:\.\d)?)+)\s*marks?", stem, re.IGNORECASE)
        terms = [float(x) for x in re.findall(r"\d+(?:\.\d)?", m.group(1))] if m else []
        if len(terms) == len(parts):
            for q, t in zip(parts, terms):
                q.marks = t
            return
        total = sum(terms) if terms else (extract_marks(stem)[1] or self.stem_marks)
        if total:
            for q in parts:
                q.marks = round(total / len(parts), 2)

    def start_main(self, n: int, rest: str) -> None:
        self._flush_main()
        self.units += 1
        self.main_start = len(self.out)
        self.main_no = n
        self.main_open = True
        self.section_reset = False
        if rest:
            self.stem.append(rest)

    def start_sub(self, label: str, rest: str) -> None:
        if not self.main_open:
            return
        if self.table and self.main_no is not None:
            if self.letter_subs and label == self.sub_label and len(label) == 1:
                # A second "(b)": the row with the next question's number was
                # lost, so this part belongs to the next question.
                self.start_main(self.main_no + 1, "")
            elif not self.had_subs and label == "b" and len(_stem_words(self.stem)) >= 4:
                # Parts start at (b): the text before it was part (a), whose
                # label OCR lost ("4 5" + "work in a cyclic process? ...").
                self._emit(f"{self.main_no}(a)", self.stem, "", self.stem_marks)
                self.stem, self.stem_marks, self.had_subs = [], None, True
        self._flush_sub()
        self.units += 1
        self.had_subs = True
        self.sub_label = label
        self.sub_lines = [rest] if rest else []

    def _current_has_marks(self) -> bool:
        lines = self.sub_lines if self.sub_label is not None else self.stem
        return any(_HAS_MARKS.search(x) for x in lines)

    def text_line(self, line: str) -> None:
        if not self.main_open:
            return  # header area, or between a section title and its first question
        (self.sub_lines if self.sub_label is not None else self.stem).append(line)

    def lone_int(self, n: int) -> None:
        if self.main_no is not None and n == self.main_no + 1:
            self.start_main(n, "")
        elif self.main_no is None and n == 1:
            self.start_main(n, "")
        elif self.sub_label is not None and self.sub_marks is None and 0 < n <= 30:
            self.sub_marks = float(n)
        elif self.sub_label is None and self.main_no is not None and self.stem_marks is None and 0 < n <= 30:
            self.stem_marks = float(n)

    def _unit_marks(self) -> float | None:
        return self.sub_marks if self.sub_label is not None else self.stem_marks

    def _unit_lines(self) -> list[str]:
        return self.sub_lines if self.sub_label is not None else self.stem

    def _main_has_marks(self) -> bool:
        return (
            self.stem_marks is not None
            or self.sub_marks is not None
            or any(q.marks is not None for q in self.out[self.main_start:])
        )

    def feed(self, line: str) -> None:
        if not self.table:
            self._feed(line)
            return
        marks = None
        m = _MARK_RE.search(line)
        if m:
            marks = float(m.group(1))
            line = _MARK_RE.sub("", line).strip()
        # A row with its own marks that starts a sentence, while the current
        # question already has its marks: the next question, its number lost.
        if (
            marks is not None
            and re.match(r"^[A-Z][a-z]*(?:\s|$)", line)
            and not _LABELLED.match(line + " ")
            and (self.main_no is None or self._main_has_marks())
        ):
            line = f"{1 if self.main_no is None else self.main_no + 1}. {line}"
        elif marks is not None:
            # "6 A household refrigerator ... 10 CO4 L3": a numbered row with
            # its own marks starts that question, even when the number isn't the
            # very next one (the page starts mid-question, or a number was lost).
            loose = re.match(r"^(\d{1,2})\s+(?=[A-Z(])", line)
            if loose and self._accept_main(int(loose.group(1)), False):
                line = f"{loose.group(1)}. {line[loose.end():]}"
        elif marks is None and self.main_open and self._unit_marks() is None and len(self._unit_lines()) < 3:
            # The marks cell can land on a row's 2nd or 3rd line instead:
            # "... U1 = 512 kJ. The processes are as 10". Not after a unit,
            # where the number is a value ("a pressure of 15 bar").
            b = _BARE_MARKS.search(line)
            before = line[: b.start()].split()[-1].lower().strip(",.") if b else ""
            if b and 0 < int(b.group(1)) <= 40 and before not in _UNITS and not re.search(r"\d", before):
                marks, line = float(b.group(1)), line[: b.start()].rstrip()
        units = self.units
        if line:
            self._feed(line)
        if not self.main_open:
            return
        if marks is not None:
            if self.sub_label is not None:
                if self.sub_marks is None:
                    self.sub_marks, self.carry = marks, None
                else:
                    self.carry = marks  # "on a beam. 10 L3": part (b)'s row, read onto (a)'s line
            elif self.stem_marks is None:
                self.stem_marks, self.carry = marks, None
            else:
                self.carry = marks
        elif self.units != units and self.carry is not None:
            if self.sub_label is not None and self.sub_marks is None:
                self.sub_marks = self.carry
            elif self.sub_label is None and self.stem_marks is None:
                self.stem_marks = self.carry
            self.carry = None

    def _feed(self, line: str) -> None:
        if _is_noise(line) and _END_WORDS.match(line):
            line = END_MARK
        if line == END_MARK:
            # Whatever follows (another page's header) starts numbering afresh.
            self._flush_main()
            self.main_no = None
            self.section = ""
            return
        if _OR.match(line) or _is_noise(line):
            return

        # A production or formula line ("S -> aA | bB", "(1) S -> AaAb") is
        # content of the current question, even when it starts with "(1)".
        if _FORMULA.search(line) and self.main_open and not _STARTS_QUESTION.match(line):
            self.text_line(line)
            return

        # A line that starts with a stray dot/dash where the number was
        # ("4." ticked over by hand) after the current question's marks tag
        # is the next question.
        if self.main_open and _LOST_NUMBER.match(line) and self._current_has_marks():
            self.start_main(self.main_no + 1, _LOST_NUMBER.sub("", line))
            return

        m = _SECTION.match(line)
        if m and len(line) <= 80:
            kind, ident = m.group(1).title(), m.group(2).upper()
            self._flush_main()
            self.section = f"{kind} {ident}"
            self.section_reset = True
            return

        m = _LONE_INT.match(line)
        if m:
            self.lone_int(int(m.group(1)))
            return

        m = _COMBO.match(line)
        if m:
            n, letter = int(m.group(1)), (m.group(2) or m.group(3)).lower()
            same = self.main_no is not None and n == self.main_no
            # A new question starts at part a). "5 b) ..." is a handwritten
            # margin mark in front of part b), not question 5.
            if same or (letter == "a" and self._accept_main(n, True)):
                if not same:
                    self.start_main(n, "")
                self.letter_subs = True
                self.start_sub(letter, m.group(4))
                return
            if self.main_no is not None and self.sub_label is not None:
                line = line[m.start(2) - 1 if m.group(2) else m.start(3):].lstrip()  # drop the stray number

        m = _MAIN_Q.match(line)
        if m and self._accept_main(int(m.group(1)), True):
            self.start_main(int(m.group(1)), m.group(2))
            self._split_inline_sub()
            return

        m = _MAIN_NUM.match(line)
        if m and self._accept_main(int(m.group(1)), False):
            self.start_main(int(m.group(1)), m.group(2))
            self._split_inline_sub()
            return

        for rx in _MAIN_LOOSE:
            m = rx.match(line)
            if m:
                n = int(m.group(1))
                expected = 1 if self.main_no is None else self.main_no + 1
                if n == expected or (self.section_reset and n > 0):
                    self.start_main(n, m.group(2))
                    self._split_inline_sub()
                    return
                break

        m = re.match(r"^([0-9])\s*[\.\)]\s+(.*)$", line)
        if m and self.letter_subs and self.sub_label in _NEXT_LETTER:
            if _DIGIT_AS_LETTER.get(m.group(1)) == _NEXT_LETTER[self.sub_label]:
                self.start_sub(_NEXT_LETTER[self.sub_label], m.group(2))
                return

        m = _SUB.match(line)
        if m and self.main_no is not None:
            letter = (m.group(1) or m.group(2)).lower()
            # OCR reads "c)" as "e)": after "b)" the next part is "c)".
            if letter == "e" and self.sub_label == "b":
                letter = "c"
            # "i)" right after "h)" is the letter i, not roman one.
            if letter != "i" or self.sub_label == "h":
                self.letter_subs = True
                self.start_sub(letter, m.group(3))
                return

        # OCR reads "(i)" as "(1)" / "(l)" / "(I)", and "(ii)"/"(iii)" as "(i)" or "()".
        if self.main_no is not None and not self.letter_subs:
            line = re.sub(r"^\((?:1|l|I|)\)\s*", "(i) ", line)
        m = _ROMAN.match(line)
        if m and self.main_no is not None:
            label = m.group(1)
            if self.letter_subs and self.sub_label is not None:
                self.sub_lines.append(f"({label}) {m.group(2)}")
            else:
                # Parts go i, ii, iii...: a repeated or backwards label is the next one.
                if self.sub_label in ROMANS and label in ROMANS and ROMANS.index(label) <= ROMANS.index(self.sub_label):
                    label = ROMANS[min(ROMANS.index(self.sub_label) + 1, len(ROMANS) - 1)]
                self.start_sub(label, m.group(2))
            return

        self.text_line(line)

    def _split_inline_sub(self) -> None:
        """Handle "Q1. a) Define ..." where the sub-part marker follows the number."""
        if not self.stem:
            return
        m = _SUB.match(self.stem[-1])
        if m:
            self.stem.pop()
            self.letter_subs = True
            self.start_sub((m.group(1) or m.group(2)).lower(), m.group(3))

    def finish(self) -> list[ParsedQuestion]:
        self._flush_main()
        return self.out


def _stem_words(stem: list[str]) -> list[str]:
    return re.findall(r"[A-Za-z]{3,}", _FIG_MARKER.sub(" ", " ".join(stem)))


def _parse(lines: list[str], table: bool = False) -> list[ParsedQuestion]:
    parser = _Parser()
    parser.table = table
    for line in lines:
        parser.feed(line)
    return parser.finish()


# ------------------------------------------------- papers laid out as a table
#
# Some papers are a ruled table: | Qn No. | question | Marks | CO | BT Level |.
# OCR reads each row's right-hand cells onto the end of the question's FIRST
# line ("The 120-N force is applied ... to one end of the 12 CO1 L3"), not the
# end of the question; the thin number in the "Qn No." column is often missed
# or misread ("I" for 1). Here the marks cells mark where each row - each
# question or part - starts.

_TABLE_TAG = re.compile(
    r"(?:^|\s)(?:(\d{1,2})\s+)?"
    r"(C[O0o]\s?-?\d{1,2}(?:\s+(?:BTL|BL|L)\s?\.?\s?[1-6])?|(?:BTL|BL|L)\s?\.?\s?[1-6])\s*$"
)
_MARK = "{{M:%s}}"
_MARK_RE = re.compile(r"\s*\{\{M:(\d{1,2}(?:\.\d)?)\}\}")
_LABELLED = re.compile(r"^(?:Q?\d{1,2}\s*(?:[\.\)]\s*)?(?:\(?[a-h]\))?|\(?[a-h]\)|\(?(?:i{1,3}|iv|v|vi{1,3}|ix|x)\))\s")
_BARE_MARKS = re.compile(r"(?<=[A-Za-z,\.\):?])\s+(\d{1,2})$")
_TICK = re.compile(r"^[A-Za-z]{1,2}$")
# Units after which a number is a value, not a marks cell.
_UNITS = {
    "bar", "atm", "pa", "kpa", "mpa", "kg", "g", "kj", "j", "kw", "w", "mm", "cm", "m", "km", "s", "min",
    "n", "kn", "k", "c", "rpm", "hz", "v", "a", "of", "to", "=", "x", "and", "is", "at", "by", "from",
}  # handwritten ticks in the number column: "NS", "Y", "V"


def _table_tag(line: str) -> tuple[str, float | None, bool]:
    """Split a row's trailing cells off a line: (line, marks or None, had cells)."""
    m = _TABLE_TAG.search(line)
    if m:
        marks = float(m.group(1)) if m.group(1) and 0 < int(m.group(1)) <= 40 else None
        return line[: m.start()].rstrip(), marks, True
    return line, None, False


def _is_table_layout(lines: list[str]) -> bool:
    fixed = [re.sub(r"(C[O0o]\s?\d{1,2})\s+1([1-6])\s*$", r"\1 L\2", ln) for ln in lines]
    rows = sum(1 for ln in fixed if _table_tag(ln)[1] is not None)
    bracketed = any(_HAS_MARKS.search(ln) for ln in lines)
    return rows >= 2 or (rows >= 1 and not bracketed)


def _table_lines(lines: list[str]) -> list[str]:
    """Rewrite a table paper's lines: marks cells become {{M:n}} markers the
    parser reads, and the OCR slips this layout causes are repaired."""
    out = []
    for line in lines:
        if _TICK.match(line):
            continue
        # OCR slips: "CO4 13" (L3), "(bA heat" ((b) A heat), "5 a Explain" (5 (a)),
        # "I An electric" (1 An: a lone I/l/| where the question number was).
        line = re.sub(r"(C[O0o]\s?\d{1,2})\s+1([1-6])\s*$", r"\1 L\2", line)
        line = re.sub(r"^\(([a-h])(?=[A-Z])", r"(\1) ", line)
        line = re.sub(r"^(\d{1,2})\s+([a-h])\s+(?=[A-Z])", r"\1 (\2) ", line)
        line = re.sub(r"^[Il|]\s+(?=[A-Z][a-z]*\s)", "1 ", line)
        # "4 5": the number cell and the marks cell of a row whose text was lost.
        m = re.match(r"^(\d{1,2})\s+(\d{1,2})$", line)
        if m:
            out.append(f"{m.group(1)}. {_MARK % m.group(2)}")
            continue
        line, marks, had = _table_tag(line)
        if marks is None and not had and _LABELLED.match(line):
            # A row's first line can end in its marks alone: "(b) ... varying load, 10".
            b = _BARE_MARKS.search(line)
            if b and 0 < int(b.group(1)) <= 40:
                line, marks = line[: b.start()].rstrip(), float(b.group(1))
        if marks is not None:
            line = f"{line} {_MARK % (int(marks) if marks == int(marks) else marks)}"
        if line.strip():
            out.append(line)
    return out


def _mains(qs: list[ParsedQuestion]) -> set[str]:
    return {re.match(r"\d+", q.number).group() for q in qs if re.match(r"\d+", q.number)}


def split_questions(text: str, infer: bool = True) -> list[ParsedQuestion]:
    """Split a paper's text into questions.

    With `infer`, papers whose printed numbers are unreadable (struck through
    by hand, smudged, cut off) are also tried without relying on numbers; that
    reading is used only when it finds clearly more questions.
    """
    lines = _clean_lines(text)
    if _is_table_layout(lines):
        # Rows are found from the marks column; the marks-tag fallback below
        # assumes tags *end* questions, which isn't true here.
        return _parse(_table_lines(lines), table=True)
    numbered = _parse(lines)
    if not infer:
        return numbered
    inferred_lines = infer_numbers(lines)
    if inferred_lines is None:
        return numbered
    inferred = _parse(inferred_lines)
    found, guessed = _mains(numbered), _mains(inferred)
    # Use the layout-based reading when the numbered one found clearly too few
    # (numbers lost on most questions), or when it keeps every numbered
    # question and only adds ones *before* the first number - the "1." just
    # under the header is the number most often ticked over or smudged.
    if len(found) < 0.6 * len(guessed):
        return inferred
    if found and found < guessed and all(int(x) < min(map(int, found)) for x in guessed - found):
        return inferred
    return numbered


# ---------------------------------------------------- questions without numbers

_HEADER_LINE = re.compile(
    r"examination|\broll\b|maximum\s*mar|duration|semester|academic\s*year|instructions?|"
    r"school\s*of|campus|vidyapeetham|university|college|institute|time\s*:|max\.?\s*marks",
    re.IGNORECASE,
)
_HAS_MARKS = re.compile(r"\[\s*\d{1,2}(?:\.\d)?(?:\s*\+\s*\d{1,2}(?:\.\d)?)*\s*marks?\b|\(\s*\d{1,2}\s*marks?\s*\)", re.IGNORECASE)
_PART_LINE = re.compile(r"^\(?(?:[a-h]|i{1,3}|iv|vi{0,3}|ix|x|\d)\s*[\)\.]\s", re.IGNORECASE)
_PREFIX = re.compile(r"^[\s\.\-~,;:'`\"*|_•]*(?:Q\s?)?(\d{1,2})?\s*[\.\)/:\-]?\s*")
_STARTS_NUMBERED = re.compile(r"^(?:Q\s?\d{1,2}|\d{1,2}\s*[\.\)/:]|\(\d{1,2}\))")


def _is_data_line(line: str) -> bool:
    letters = len(re.findall(r"[A-Za-z]", line))
    return letters < 0.25 * len(line)


def infer_numbers(lines: list[str]) -> list[str] | None:
    """Put "Q<n>." in front of each question in a paper whose numbers OCR lost.

    A question ends once its marks tag ("[5 Marks]") has appeared; the next line
    that starts a sentence - not a part like "a)", not a data line like
    "12, 15, 18", not a lowercase continuation - starts the next question.
    Any digit left in front of that line ("2 A dataset ...") is used as the
    number when it fits the sequence. Returns None when the paper doesn't look
    like that (fewer than two marks tags).
    """
    if sum(1 for l in lines if _HAS_MARKS.search(l)) < 2:
        return None
    start = 0
    for i, line in enumerate(lines[:20]):
        # Header lines are short; a long line mentioning "campus" or
        # "examination" is already a question.
        if len(line) <= 70 and _HEADER_LINE.search(line) and not _HAS_MARKS.search(line):
            start = i + 1

    out = lines[:start]
    expected, started, seen_marks = 1, False, False
    for line in lines[start:]:
        if line == END_MARK or _is_noise(line):
            out.append(line)
            continue
        is_part = bool(_PART_LINE.match(line))
        m = _PREFIX.match(line)
        rest = line[m.end():]
        stray = int(m.group(1)) if m.group(1) else None
        begins_sentence = (
            bool(rest[:1].isupper())
            and not is_part
            and not _is_data_line(line)
            and not _FORMULA.search(line)
            and not (_ARROW.search(line) and len(re.findall(r"[A-Za-z]{3,}", rest)) < 6)
            and len(re.findall(r"[A-Za-z]{3,}", rest)) >= 3  # a sentence, not "Grammar G1"
        )
        if begins_sentence and (not started or seen_marks):
            if stray is not None and expected <= stray <= expected + 3:
                n = stray
            else:
                n = expected
            out.append(f"Q{n}. {rest}")
            expected, started = n + 1, True
            seen_marks = bool(_HAS_MARKS.search(line))
            continue
        out.append(line)
        if _HAS_MARKS.search(line):
            seen_marks = True
    return out
