"""Turn an uploaded file (PDF, image or text) into plain text.

Digital PDFs are read directly. Images, and PDF pages with no text layer
(scans, phone photos saved as PDF), go through OCR:

* RapidOCR (pip install, no system program needed) when installed. It reads
  phone photos - tilted, unevenly lit, slightly blurred - far better.
* Tesseract otherwise, if the `tesseract` program is installed.

Engine order can be forced with PYQ_OCR=rapidocr|tesseract.
"""

from __future__ import annotations

import io
import os
import shutil
import threading
import unicodedata
from dataclasses import dataclass, field

import fitz  # PyMuPDF

from .config import TESSERACT_CMD

# A page with fewer real characters than this is treated as a scan.
_MIN_TEXT_CHARS = 40
# Phone photos are often 4000px+; OCR is as accurate and much faster at this size.
_MAX_SIDE = 2400

_OCR_PREF = os.getenv("PYQ_OCR", "").strip().lower()


@dataclass
class ExtractResult:
    text: str
    pages: int = 0
    ocr_used: bool = False
    warnings: list[str] = field(default_factory=list)


class ExtractError(ValueError):
    pass


NO_OCR_MESSAGE = (
    "Photos and scanned pages need OCR, which isn't set up on this server. "
    "Install it with `pip install -r backend/requirements-ocr.txt` (or use the Docker image)."
)


# ------------------------------------------------------------------ engines

_rapid_lock = threading.Lock()
_rapid_engine = None
_rapid_kind = ""


def _rapid():
    """Load RapidOCR once. Supports both the `rapidocr` (v2+) and the older
    `rapidocr_onnxruntime` package. Returns None when neither is installed."""
    global _rapid_engine, _rapid_kind
    if _rapid_engine is not None:
        return _rapid_engine
    with _rapid_lock:
        if _rapid_engine is not None:
            return _rapid_engine
        try:
            from rapidocr import RapidOCR  # type: ignore

            _rapid_engine, _rapid_kind = RapidOCR(), "v2"
        except Exception:
            try:
                from rapidocr_onnxruntime import RapidOCR  # type: ignore

                _rapid_engine, _rapid_kind = RapidOCR(), "v1"
            except Exception:
                return None
    return _rapid_engine


def _rapid_installed() -> bool:
    import importlib.util

    return any(importlib.util.find_spec(m) is not None for m in ("rapidocr", "rapidocr_onnxruntime"))


def _tesseract_installed() -> bool:
    try:
        import pytesseract  # noqa: F401
    except ImportError:
        return False
    return bool(TESSERACT_CMD) or shutil.which("tesseract") is not None


def ocr_engine() -> str:
    """Name of the OCR engine that will be used, or "" when none is available."""
    order = ["tesseract", "rapidocr"] if _OCR_PREF == "tesseract" else ["rapidocr", "tesseract"]
    for name in order:
        if name == "rapidocr" and _rapid_installed():
            return name
        if name == "tesseract" and _tesseract_installed():
            return name
    return ""


def ocr_available() -> bool:
    return bool(ocr_engine())


def _lines_from_boxes(items: list[tuple[list, str]]) -> str:
    """Rebuild reading order from OCR boxes (4 corner points each, clockwise
    from top-left).

    OCR usually returns whole lines, but a line can come back in pieces (e.g.
    the marks column on the far right). A piece joins a line only when it starts
    to the right of where that line ends and its left edge sits at the height of
    the line's right edge. Comparing edges, not whole boxes, keeps tilted photos
    working: a long tilted line has a tall bounding box that would otherwise
    swallow the line above or below it.
    """
    pieces = []
    for box, text in items:
        text = (text or "").strip()
        if not text or len(box) < 4:
            continue
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = [(float(p[0]), float(p[1])) for p in box[:4]]
        pieces.append({
            "text": text,
            "left": min(x0, x3),
            "right": max(x1, x2),
            "lc": (y0 + y3) / 2,  # centre of the left edge
            "rc": (y1 + y2) / 2,  # centre of the right edge
            "h": max(abs(y3 - y0), abs(y2 - y1), 1.0),
        })
    if not pieces:
        return ""
    pieces.sort(key=lambda p: (p["lc"], p["left"]))

    lines: list[list[dict]] = []
    for p in pieces:
        best, best_gap = None, None
        for line in lines:
            last = line[-1]
            if p["left"] < last["right"] - 0.25 * p["h"]:
                continue  # overlaps horizontally: a different line
            gap = abs(p["lc"] - last["rc"])
            if gap <= 0.6 * min(p["h"], last["h"]) and (best_gap is None or gap < best_gap):
                best, best_gap = line, gap
        if best is not None:
            best.append(p)
        else:
            lines.append([p])
    lines.sort(key=lambda line: line[0]["lc"])
    return "\n".join(" ".join(p["text"] for p in line) for line in lines)


def _ocr_rapid(image) -> str:
    import numpy as np

    engine = _rapid()
    if engine is None:
        raise ExtractError(NO_OCR_MESSAGE)
    arr = np.asarray(image.convert("RGB"))
    out = engine(arr)
    if _rapid_kind == "v2":
        boxes = getattr(out, "boxes", None)
        txts = getattr(out, "txts", None)
        if boxes is None or txts is None:
            return ""
        return _lines_from_boxes([(b.tolist() if hasattr(b, "tolist") else b, t) for b, t in zip(boxes, txts)])
    result = out[0] if isinstance(out, tuple) else out
    return _lines_from_boxes([(item[0], item[1]) for item in (result or [])])


def _ocr_tesseract(image) -> str:
    import pytesseract

    if TESSERACT_CMD:
        pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD
    # psm 6 = "a single uniform block of text"; works best on exam papers.
    return pytesseract.image_to_string(image.convert("L"), config="--psm 6")


def _prepare(image):
    from PIL import ImageOps

    image = ImageOps.exif_transpose(image)  # phone photos carry their rotation in EXIF
    if max(image.size) > _MAX_SIDE:
        image.thumbnail((_MAX_SIDE, _MAX_SIDE))
    # Stretch contrast: dim or unevenly lit photos otherwise lose whole lines in
    # text detection. Grey + autocontrast also drops paper tint and shadows.
    return ImageOps.autocontrast(image.convert("L"), cutoff=1).convert("RGB")


def _ocr_image(image) -> str:
    engine = ocr_engine()
    if not engine:
        raise ExtractError(NO_OCR_MESSAGE)
    image = _prepare(image)
    text = _ocr_rapid(image) if engine == "rapidocr" else _ocr_tesseract(image)
    # RapidOCR's default model also reads Chinese and returns full-width
    # punctuation ("？", "（", "，"); NFKC maps those to plain ASCII.
    return unicodedata.normalize("NFKC", text)


def _ocr_page(page: "fitz.Page") -> str:
    from PIL import Image

    pix = page.get_pixmap(dpi=250)
    image = Image.frombytes("RGB" if pix.n >= 3 else "L", (pix.width, pix.height), pix.samples)
    return _ocr_image(image)


# ------------------------------------------------------------------ files


def extract_pdf(data: bytes) -> ExtractResult:
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:  # PyMuPDF raises several unrelated types
        raise ExtractError("This file could not be opened as a PDF.") from exc

    result = ExtractResult(text="", pages=doc.page_count)
    can_ocr = ocr_available()
    skipped_scans = 0
    parts: list[str] = []

    for page in doc:
        text = page.get_text("text")
        if len(text.strip()) >= _MIN_TEXT_CHARS:
            parts.append(text)
            continue
        if can_ocr:
            parts.append(_ocr_page(page))
            result.ocr_used = True
        else:
            skipped_scans += 1
            parts.append(text)

    doc.close()
    if skipped_scans:
        result.warnings.append(
            f"{skipped_scans} page(s) look scanned, but OCR isn't set up on this server, so they were skipped."
        )
    result.text = "\n".join(parts)
    return result


def extract_image(data: bytes) -> ExtractResult:
    if not ocr_available():
        raise ExtractError(NO_OCR_MESSAGE)
    from PIL import Image

    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except Exception as exc:
        raise ExtractError("This file could not be opened as an image.") from exc
    text = _ocr_image(image)
    warnings = [] if text.strip() else ["No text could be read from this photo. Try a sharper, well-lit photo."]
    return ExtractResult(text=text, pages=1, ocr_used=True, warnings=warnings)


IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp")


def extract_file(filename: str, data: bytes) -> ExtractResult:
    name = filename.lower()
    if name.endswith(".pdf") or data[:5] == b"%PDF-":
        return extract_pdf(data)
    if name.endswith(IMAGE_EXTS):
        return extract_image(data)
    if name.endswith((".txt", ".md")):
        return ExtractResult(text=data.decode("utf-8", errors="replace"), pages=1)
    raise ExtractError("Unsupported file type. Upload a PDF, an image, or a .txt file.")
