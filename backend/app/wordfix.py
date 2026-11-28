"""Put back spaces that OCR dropped.

RapidOCR's default model sometimes runs English words together, especially
on photos: "Explain theBanker'salgorithmfordeadlockavoidancewithanexample".
That breaks topic matching, so OCR text is repaired here:

1. Cheap boundary rules: "theBanker" -> "the Banker", "call?Give" -> "call? Give",
   "processesP1" -> "processes P1", "string7,0" -> "string 7,0".
2. Long letter runs that aren't a known word are split into known words with
   a shortest-path search (fewest words, no unknown letters if possible).

The vocabulary is a built-in list of common English and exam words, plus the
words of the subject's syllabus and earlier questions, plus every word that
appears correctly spaced elsewhere in the same paper. No external word list
is needed.
"""

from __future__ import annotations

import re

COMMON = set(
    """a about above across after again against all also although always am among an and another any are around as at
    be because been before being below between both but by can cannot case could did do does doing done down during each
    either else etc even every few first for from further get give given gives has have having here how however i if in
    into is it its itself just last least less like long made make makes many may might more most much must my need
    neither new next no nor not now of off often on once one only or other others our out over own part per same several
    shall should show shown since so some such than that the their them then there these they this those through thus
    to too two three four five six seven eight nine ten under until up upon us use used uses using very via was way we
    well were what when where whether which while who whom whose why will with within without would write written yes
    yet you your
    answer answers any briefly brief calculate classify compare comparing comparison compute consider considering
    define definition derive describe description design determine diagram diagrams difference differences different
    differentiate discuss distinguish draw elaborate enumerate evaluate example examples explain explaining figure find
    following illustrate justify list mention method methods name neat note notes obtain outline prove short sketch solve
    state suitable type types various
    advantage advantages application applications algorithm algorithms average basic block case concept condition
    conditions content contents data detail detailed function functions main marks model number numbers order principle
    problem problems process processes program programs role step steps structure system systems table time total value
    values work working""".split()
)

_WORD = re.compile(r"[A-Za-z]+")


def build_vocab(*texts: str) -> set[str]:
    vocab = set(COMMON)
    for text in texts:
        for w in _WORD.findall(text or ""):
            if len(w) >= 3:
                vocab.add(w.lower())
    return vocab


def _split_run(run: str, vocab: set[str]) -> str:
    """Split one letter run into vocabulary words, or return it unchanged.

    Shortest-path over the run: a known word costs 1. An unknown chunk (an
    OCR typo like "aigorithm", or a word we've never seen) costs 4 plus a bit
    per letter, so known words are always preferred but one bad word doesn't
    stop "aigorithmfordeadlock" from becoming "aigorithm for deadlock".
    """
    low = run.lower()
    n = len(low)
    INF = float("inf")
    cost = [0.0] + [INF] * n
    back = [0] * (n + 1)
    for i in range(1, n + 1):
        for j in range(max(0, i - 24), i):
            piece = low[j:i]
            if piece in vocab:
                c = cost[j] + 1.0
            elif n >= 10:
                c = cost[j] + 4.0 + 0.5 * (i - j)
            elif i - j == 1:
                c = cost[j] + 3.0
            else:
                continue
            if c < cost[i]:
                cost[i], back[i] = c, j
    parts = []
    i = n
    while i > 0:
        parts.append((back[i], i))
        i = back[i]
    parts.reverse()
    if len(parts) < 2:
        return run
    known = [(a, b) for a, b in parts if low[a:b] in vocab]
    unknown = [(a, b) for a, b in parts if low[a:b] not in vocab]
    known_letters = sum(b - a for a, b in known)
    # Accept only if real words explain most of the run: at most one unknown
    # chunk, known words cover at least half the letters, and if there is an
    # unknown chunk, at least one real word of 3+ letters was found beside it.
    if len(unknown) > 1 or known_letters < 0.5 * n:
        return run
    if unknown and not any(b - a >= 3 for a, b in known):
        return run
    return " ".join(run[a:b] for a, b in parts)


def looks_run_together(text: str) -> bool:
    """True when a noticeable share of the letters sit in implausibly long
    "words" - the sign of OCR that dropped spaces."""
    words = _WORD.findall(text)
    letters = sum(len(w) for w in words)
    if letters < 40:
        return any(len(w) >= 13 for w in words)
    long_letters = sum(len(w) for w in words if len(w) >= 15)
    return long_letters / letters > 0.08


def fix_spacing(text: str, extra_vocab: set[str] | None = None) -> str:
    """`extra_vocab`: trusted words (syllabus, earlier questions). Words seen in
    `text` itself are only used as split pieces, never trusted as-is, because a
    run-together "processand" also appears in the text as one "word".

    Text that is already spaced normally is returned untouched: splitting it
    would only damage real words ("processor" -> "process or", "SysTick")."""
    if not looks_run_together(text):
        return text
    # Boundary rules first; they are safe on any text.
    text = re.sub(r"(?<=[a-z]{2})(?=[A-Z][a-z])", " ", text)  # theBanker -> the Banker
    text = re.sub(r"(?<=[a-z]{3})(?=[A-Z]\d)", " ", text)  # processesP1 -> processes P1
    text = re.sub(r"(?<=[a-z]{3})(?=\d)", " ", text)  # string7 -> string 7
    text = re.sub(r"(?<=[a-z\)][\.\?\!:;,])(?=[A-Z])", " ", text)  # call?Give -> call? Give

    trusted = COMMON | {w.lower() for w in (extra_vocab or set())}
    seen = {w.lower() for w in _WORD.findall(text) if 3 <= len(w) <= 14}
    pieces = trusted | seen

    def repl(m: re.Match) -> str:
        word = m.group(0)
        low = word.lower()
        # Keep known words and acronyms / odd casing (SJF, LOOK, TLB, LooK).
        if low in trusted or any(c.isupper() for c in word[1:]):
            return word
        # Keep inflected forms of known words whole: "machines", "scheduled".
        for suffix in ("s", "es", "ed", "ing", "ly", "er"):
            base = low[: -len(suffix)]
            if low.endswith(suffix) and len(base) >= 3 and (base in pieces or base + "e" in pieces):
                return word
        return _split_run(word, pieces - {low})

    # Banker'salgorithm: the possessive s belongs to the word before the apostrophe.
    text = re.sub(r"'s(?=[a-z]{3})", "'s ", text)
    return _WORD.sub(repl, text)
