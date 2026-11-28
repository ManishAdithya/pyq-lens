"""Find diagrams in an OCR'd photo and cut them out.

State diagrams, circuits, transition tables and PCP dominoes come out of OCR
as runs of short scattered labels ("q4", "1", "0|0R,1|1R", "011"). Left in
the text they break question splitting and pollute topic matching, and the
picture itself - which the question needs ("minimise the DFA given below") -
would be lost.

So a run of such lines becomes a figure: its region is cropped from the photo
and replaced in the text by a marker, [[FIG <id>]], which follows the text
into its question. The paper keeps the crop next to that question.
"""

from __future__ import annotations

import io
import re
import uuid
from dataclasses import dataclass

MARKER = "[[FIG {id}]]"
MARKER_RE = re.compile(r"\[\[FIG ([0-9a-f]{12})\]\]")

_MARKS = re.compile(r"\[\s*\d{1,2}(?:\.\d)?(?:\s*\+\s*\d{1,2}(?:\.\d)?)*\s*marks?", re.IGNORECASE)
# Question / part numbers: "Q4.", "4.", "b)", "(ii)" - with punctuation, so a
# state label like "q4" is not taken for question 4.
_NUMBERED = re.compile(r"^\s*(?:Q\s?\d{1,2}\s*[\.\):]|\d{1,2}\s*[\.\):/]\s|\(?[a-hA-H]\s*[\)\.]\s|\(?(?:i{1,3}|iv|vi{0,3}|ix|x)[\)\.]\s)")
_PRODUCTION = re.compile(r"^(?:\(?\d{1,2}\)?\s*)?[A-Z][A-Za-z0-9'_]{0,3}\s*(?:->|→|⇒|::=)")
_NUMBER_LIST = re.compile(r"^\s*-?\d+(?:\.\d+)?(?:\s*,\s*-?\d+(?:\.\d+)?){3,}")
_WORD = re.compile(r"[A-Za-z]{3,}")
# Summary tables printed under some papers ("CO | Marks | BTL ...") are not
# part of any question.
_SUMMARY_PARTS = (re.compile(r"\bmarks?\b", re.I), re.compile(r"\bC[O0]\s?\d|\bC[O0]\b"))


@dataclass
class Figure:
    id: str
    jpeg: bytes


def _diagram_like(text: str) -> bool:
    """A line that is labels from a drawing rather than prose."""
    t = text.strip()
    if not t or _MARKS.search(t) or _NUMBERED.match(t) or _PRODUCTION.match(t) or _NUMBER_LIST.match(t):
        return False
    if len(_WORD.findall(t)) >= 4:
        return False  # reads as a sentence
    tokens = t.split()
    short = sum(1 for tok in tokens if len(tok) <= 6)
    return len(t) <= 24 or short >= 0.7 * len(tokens)


def extract_figures(lines: list[tuple], original=None) -> tuple[list[str], list[Figure]]:
    """lines: (text, score, geom) from OCR, geom = {top, bottom, left, right, h, img}.

    Returns the text lines with each figure replaced by its marker, and the
    figures. A figure needs at least two diagram-like lines and three labels,
    so a lone "1" (a question number on its own line) is never taken.
    """
    out: list[str] = []
    figures: list[Figure] = []
    i = 0
    while i < len(lines):
        j = i
        while j < len(lines) and _diagram_like(lines[j][0]):
            j += 1
        run = lines[i:j]
        labels = sum(len(line[0].split()) for line in run)
        if len(run) >= 2 and labels >= 3 and not all(re.fullmatch(r"\d{1,2}", ln[0].strip()) for ln in run):
            texts = " ".join(ln[0] for ln in run)
            if all(rx.search(texts) for rx in _SUMMARY_PARTS):
                pass  # drop marks summary tables entirely
            else:
                fig = _crop(run, original)
                if fig is not None:
                    figures.append(fig)
                    out.append(MARKER.format(id=fig.id))
            i = j
            continue
        if j == i:
            out.append(lines[i][0])
            i += 1
        else:
            out.extend(ln[0] for ln in run)
            i = j
    return out, figures


def _crop(run: list[tuple], original=None) -> Figure | None:
    """Crop the region of a run of diagram lines. Lines can come from different
    OCR passes (different scale and margin), so each is mapped back to the
    original photo first, and the crop is taken from that photo."""
    boxes = []
    for ln in run:
        g = ln[2] if len(ln) > 2 else None
        if not g:
            continue
        scale, pad = g.get("scale", 1.0), g.get("pad", 0)
        boxes.append(tuple((v - pad) / scale for v in (g["left"], g["top"], g["right"], g["bottom"])) + (g["h"] / scale,))
    img = original if original is not None else (run[0][2].get("img") if len(run[0]) > 2 and run[0][2] else None)
    if not boxes or img is None:
        return None
    h = max(b[4] for b in boxes)
    # Drawn edges and arrows reach beyond the labels: pad generously.
    left = max(0, min(b[0] for b in boxes) - 7.0 * h)
    top = max(0, min(b[1] for b in boxes) - 2.0 * h)
    right = min(img.width, max(b[2] for b in boxes) + 6.0 * h)
    bottom = min(img.height, max(b[3] for b in boxes) + 2.0 * h)
    if bottom - top < 2 * h or right - left < 4 * h:
        return None
    crop = img.crop((int(left), int(top), int(right), int(bottom))).convert("L")
    if crop.width > 1000:
        crop = crop.resize((1000, round(crop.height * 1000 / crop.width)))
    buf = io.BytesIO()
    crop.save(buf, "JPEG", quality=75, optimize=True)
    return Figure(uuid.uuid4().hex[:12], buf.getvalue())
