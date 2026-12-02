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
import re
import shutil
import threading
import unicodedata
from dataclasses import dataclass, field

import fitz  # PyMuPDF

from .config import OCR_DET_SIDE, OCR_PASSES, OCR_REC_BATCH, OCR_THREADS, TESSERACT_CMD

# A page with fewer real characters than this is treated as a scan.
_MIN_TEXT_CHARS = 40
# Phone photos are often 4000px+; OCR is as accurate and much faster at this size.
_MAX_SIDE = 2400
# ...and photos smaller than this (WhatsApp-compressed) are enlarged first.
_MIN_SIDE = 1600

_OCR_PREF = os.getenv("PYQ_OCR", "").strip().lower()


@dataclass
class ExtractResult:
    text: str
    pages: int = 0
    ocr_used: bool = False
    warnings: list[str] = field(default_factory=list)
    # Diagrams cut out of photos; the text holds a [[FIG id]] marker for each.
    figures: list = field(default_factory=list)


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

            params: dict = {
                # One thread each: predictable memory, and Render Free has a
                # fraction of one CPU anyway.
                "EngineConfig.onnxruntime.intra_op_num_threads": OCR_THREADS,
                "EngineConfig.onnxruntime.inter_op_num_threads": 1,
            }
            if OCR_DET_SIDE:
                params.update({"Det.limit_type": "max", "Det.limit_side_len": OCR_DET_SIDE})
            if OCR_REC_BATCH:
                params.update({"Rec.rec_batch_num": OCR_REC_BATCH, "Cls.cls_batch_num": OCR_REC_BATCH})
            _rapid_engine, _rapid_kind = RapidOCR(params=params), "v2"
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


def _lines_from_boxes(items: list[tuple]) -> str:
    return "\n".join(line[0] for line in _build_lines(items))


def _build_lines(items: list[tuple]) -> list[tuple[str, float]]:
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
    for item in items:
        box, text = item[0], item[1]
        score = float(item[2]) if len(item) > 2 and item[2] is not None else 1.0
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
            "score": score,
        })
    if not pieces:
        return []

    # Page tilt, from the long pieces (short ones give noisy angles). A piece far
    # to the right - typically "[5 Marks] [CO2] [L3]" - is compared with where its
    # line would be *at that x*, not where the line's text happens to end.
    slopes = sorted(
        (p["rc"] - p["lc"]) / (p["right"] - p["left"])
        for p in pieces
        if p["right"] - p["left"] > 6 * p["h"]
    )
    slope = slopes[len(slopes) // 2] if slopes else 0.0

    # Left to right, so a line exists before the pieces to its right look for it.
    pieces.sort(key=lambda p: (p["left"], p["lc"]))
    lines: list[list[dict]] = []
    for p in pieces:
        best, best_gap = None, None
        for line in lines:
            last = line[-1]
            if p["left"] < last["right"] - 0.25 * p["h"]:
                continue  # overlaps horizontally: a different line
            expected = last["rc"] + slope * (p["left"] - last["right"])
            gap = abs(p["lc"] - expected)
            if gap <= 0.6 * min(p["h"], last["h"]) and (best_gap is None or gap < best_gap):
                best, best_gap = line, gap
        if best is not None:
            best.append(p)
        else:
            lines.append([p])
    # Reading order: by each line's height at the left margin, untilted.
    left_x = min(p["left"] for p in pieces)
    lines.sort(key=lambda line: line[0]["lc"] - slope * (line[0]["left"] - left_x))
    return [
        (
            " ".join(p["text"] for p in line),
            sum(p["score"] for p in line) / len(line),
            {
                "top": min(p["lc"] - p["h"] / 2 for p in line),
                "bottom": max(p["rc"] + p["h"] / 2 for p in line),
                "left": min(p["left"] for p in line),
                "right": max(p["right"] for p in line),
                "h": max(p["h"] for p in line),
            },
        )
        for line in lines
    ]


def _line_sim(a: str, b: str) -> float:
    ka = re.sub(r"[^a-z0-9]", "", a.lower())
    kb = re.sub(r"[^a-z0-9]", "", b.lower())
    sa = {ka[i : i + 3] for i in range(max(0, len(ka) - 2))}
    sb = {kb[i : i + 3] for i in range(max(0, len(kb) - 2))}
    return len(sa & sb) / len(sa | sb) if sa and sb else float(ka == kb)


def _merge_passes(a: list[tuple], b: list[tuple]) -> list[tuple]:
    """Merge two OCR readings of the same photo, line by line.

    Lines both passes read are matched up and the more confident reading wins;
    a line only one pass caught (often the top or bottom line, at the photo's
    edge) is kept in its place.
    """
    out: list[tuple] = []
    i = j = 0
    while i < len(a) and j < len(b):
        if _line_sim(a[i][0], b[j][0]) >= 0.45:
            out.append(a[i] if a[i][1] >= b[j][1] else b[j])
            i, j = i + 1, j + 1
        elif any(_line_sim(a[i][0], b[k][0]) >= 0.45 for k in range(j + 1, min(j + 3, len(b)))):
            out.append(b[j])  # a line only pass B caught
            j += 1
        elif any(_line_sim(a[k][0], b[j][0]) >= 0.45 for k in range(i + 1, min(i + 3, len(a)))):
            out.append(a[i])  # a line only pass A caught
            i += 1
        else:
            out.append(a[i] if a[i][1] >= b[j][1] else b[j])
            i, j = i + 1, j + 1
    out.extend(a[i:])
    out.extend(b[j:])
    return out


def _ocr_rapid(image) -> list[tuple]:
    lines = _ocr_rapid_lines(image)
    for line in lines:
        line[2]["img"] = image
        line[2]["scale"] = image.info.get("pyq_scale", 1.0)
        line[2]["pad"] = image.info.get("pyq_pad", 0)
    return lines


def _ocr_rapid_lines(image) -> list[tuple]:
    import numpy as np

    engine = _rapid()
    if engine is None:
        raise ExtractError(NO_OCR_MESSAGE)
    if _rapid_kind == "v2":
        # Explicit flags: a detection-only call (see _upright) must not leave
        # the shared engine without recognition.
        out = engine(np.asarray(image.convert("RGB")), use_det=True, use_cls=True, use_rec=True)
    else:
        out = engine(np.asarray(image.convert("RGB")))
    if _rapid_kind == "v2":
        boxes = getattr(out, "boxes", None)
        txts = getattr(out, "txts", None)
        scores = getattr(out, "scores", None) or [None] * len(txts or [])
        if boxes is None or txts is None:
            return []
        return _build_lines([
            (b.tolist() if hasattr(b, "tolist") else b, t, sc) for b, t, sc in zip(boxes, txts, scores)
        ])
    result = out[0] if isinstance(out, tuple) else out
    return _build_lines([(item[0], item[1], item[2] if len(item) > 2 else None) for item in (result or [])])


def _ocr_tesseract(image) -> str:
    import pytesseract

    if TESSERACT_CMD:
        pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD
    # psm 6 = "a single uniform block of text"; works best on exam papers.
    return pytesseract.image_to_string(image.convert("L"), config="--psm 6")


def _prepare(image, target_side: int | None = None, pad: int | None = None):
    from PIL import Image, ImageOps

    image = ImageOps.exif_transpose(image)  # phone photos carry their rotation in EXIF
    original_width = image.width
    if max(image.size) > _MAX_SIDE:
        image = image.copy()
        image.thumbnail((_MAX_SIDE, _MAX_SIDE))
    if max(image.size) < (target_side or _MIN_SIDE):
        # WhatsApp shrinks photos to ~700-1600px; the small print in them reads
        # noticeably better (fewer dropped letters) after enlarging.
        scale = min(3.0, (target_side or _MIN_SIDE) / max(image.size))
        image = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
    # Stretch contrast: dim or unevenly lit photos otherwise lose whole lines in
    # text detection. Grey + autocontrast also drops paper tint and shadows.
    image = ImageOps.autocontrast(image.convert("L"), cutoff=1)
    # A white margin: text detection can miss lines that touch the photo's edge.
    if pad is None:
        pad = max(24, min(image.size) // 25)
    scale = image.width / original_width
    if pad:
        image = ImageOps.expand(image, border=pad, fill=255)
    out = image.convert("RGB")
    out.info["pyq_scale"], out.info["pyq_pad"] = scale, pad or 0
    return out


def _upright(image):
    """Turn sideways photos upright.

    WhatsApp strips the EXIF rotation, so a page photographed in landscape
    arrives on its side. Text detection alone (fast, ~0.3 s) shows it: on an
    upright page text lines are wide boxes, on a sideways page they are tall.
    Only then are the two possible turns compared with a quick read.
    """
    import numpy as np
    from PIL import ImageOps

    engine = _rapid()
    if engine is None or _rapid_kind != "v2":
        return image
    small = image.copy()
    # 640 px is plenty to tell wide text lines from tall ones (same verdict as
    # 1100 px on all 30 test photos) and costs much less on a slow CPU.
    small.thumbnail((640, 640))
    small = ImageOps.autocontrast(small.convert("L"), cutoff=1).convert("RGB")
    try:
        boxes = engine(np.asarray(small), use_det=True, use_cls=False, use_rec=False).boxes
    except Exception:
        return image
    if boxes is None or len(boxes) == 0:
        return image
    wide = tall = 0
    for b in boxes:
        b = np.asarray(b, dtype=float)
        w, h = np.linalg.norm(b[1] - b[0]), np.linalg.norm(b[3] - b[0])
        if w > 2 * h:
            wide += 1
        elif h > 2 * w:
            tall += 1
    if tall < max(3, 2 * wide):
        return image

    def readable(angle: int) -> float:
        out = engine(np.asarray(small.rotate(angle, expand=True)), use_det=True, use_cls=True, use_rec=True)
        if out.txts is None:
            return 0.0
        return sum(len(t) * s for t, s in zip(out.txts, out.scores) if s > 0.8)

    angle = max((90, 270), key=readable)
    return image.rotate(angle, expand=True)


def _ocr_image(image) -> str:
    return _ocr_image_with_figures(image)[0]


# Only one photo is OCR'd at a time. Each read briefly needs a few hundred MB;
# two at once could push a 512 MB server over its limit. A second upload just
# waits a few seconds.
_ocr_gate = threading.Lock()


def _release_memory() -> None:
    """Hand freed memory back to the OS (glibc otherwise keeps it reserved)."""
    import gc

    gc.collect()
    try:
        import ctypes

        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except (OSError, AttributeError):
        pass  # not Linux/glibc


def _ocr_image_with_figures(image) -> tuple[str, list]:
    with _ocr_gate:
        try:
            return _ocr_image_with_figures_unlocked(image)
        finally:
            _release_memory()


def _ocr_image_with_figures_unlocked(image) -> tuple[str, list]:
    from .figures import extract_figures

    engine = ocr_engine()
    if not engine:
        raise ExtractError(NO_OCR_MESSAGE)
    if engine == "rapidocr":
        from PIL import ImageOps

        image = _upright(ImageOps.exif_transpose(image))
    figures: list = []
    if engine == "tesseract":
        text = _ocr_tesseract(_prepare(image))
    else:
        if max(image.size) < _MIN_SIDE and OCR_PASSES == 2:
            # Small (e.g. WhatsApp) photos: which lines near the edges get detected
            # flips with tiny changes in size and margin, so read twice with
            # different preparations and merge. Costs ~2 s more per photo.
            first = _ocr_rapid(_prepare(image, target_side=_MIN_SIDE, pad=0))
            second = _ocr_rapid(_prepare(image, target_side=int(_MIN_SIDE * 0.9), pad=60))
            lines = _merge_passes(first, second)
        else:
            lines = _ocr_rapid(_prepare(image))
        texts, figures = extract_figures(lines, image)
        text = "\n".join(texts)
    # RapidOCR's default model also reads Chinese and returns full-width
    # punctuation ("？", "（", "，"); NFKC maps those to plain ASCII.
    return unicodedata.normalize("NFKC", text), figures


def _page_photo(page: "fitz.Page"):
    """The photo itself, when a page is just one image filling it (what phone
    "image to PDF" apps make). Reading it directly keeps its own resolution
    and uses no more memory than uploading the photo. None otherwise."""
    from PIL import Image

    try:
        images = page.get_images(full=True)
        if len(images) != 1:
            return None
        xref = images[0][0]
        rects = page.get_image_rects(xref)
        area = page.rect.width * page.rect.height
        if not rects or rects[0].width * rects[0].height < 0.85 * area:
            return None
        raw = page.parent.extract_image(xref)
        image = Image.open(io.BytesIO(raw["image"]))
        # A 12 MP camera photo is shrunk to _MAX_SIDE for OCR anyway; JPEGs can
        # be decoded straight at (about) that size, which saves ~100 MB.
        image.draft("RGB", (_MAX_SIDE, _MAX_SIDE))
        image.load()
        if max(image.size) > _MAX_SIDE:
            image.thumbnail((_MAX_SIDE, _MAX_SIDE), Image.LANCZOS)
        if image.mode not in ("RGB", "L"):
            image = image.convert("RGB")
        return image
    except Exception:  # unusual encodings (JBIG2, masks ...): draw the page instead
        return None


def _ocr_page(page: "fitz.Page") -> str:
    from PIL import Image

    photo = _page_photo(page)
    if photo is not None:
        return _ocr_image(photo)

    # 250 dpi reads an A4 scan well, but phone "image to PDF" apps make one
    # point per photo pixel, so a 1200x1600 WhatsApp photo is a 1200x1600 pt
    # page: at 250 dpi that is 4167x5556 px and peaks near 570 MB, which
    # crashes a 512 MB server (a camera photo: ~2.8 GB). OCR shrinks images to
    # _MAX_SIDE anyway, so never draw the page larger than that.
    longest = max(page.rect.width, page.rect.height) or 1
    zoom = min(250 / 72, _MAX_SIDE / longest)
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
    image = Image.frombytes("RGB" if pix.n >= 3 else "L", (pix.width, pix.height), pix.samples)
    del pix  # the image holds its own copy of the pixels
    return _ocr_image(image)


# ------------------------------------------------------------------ files


def open_pdf(data: bytes) -> "fitz.Document":
    try:
        return fitz.open(stream=data, filetype="pdf")
    except Exception as exc:  # PyMuPDF raises several unrelated types
        raise ExtractError("This file could not be opened as a PDF.") from exc


def _pdf_page_text(page: "fitz.Page", can_ocr: bool) -> tuple[str, bool, bool]:
    """(text, ocr_used, skipped): the page's text layer, or OCR when it has none."""
    text = page.get_text("text")
    if len(text.strip()) >= _MIN_TEXT_CHARS:
        return text, False, False
    if can_ocr:
        return _ocr_page(page), True, False
    return text, False, True


def pdf_page_preview(page: "fitz.Page", side: int = 700) -> bytes:
    """A small JPEG of the page, for checking which paper it belongs to."""
    from PIL import Image

    longest = max(page.rect.width, page.rect.height) or 1
    zoom = side / longest
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
    image = Image.frombytes("RGB" if pix.n >= 3 else "L", (pix.width, pix.height), pix.samples)
    buf = io.BytesIO()
    image.convert("RGB").save(buf, "JPEG", quality=70)
    return buf.getvalue()


def extract_pdf_page(data: bytes, number: int) -> ExtractResult:
    """Read one page (0-based) of a PDF."""
    doc = open_pdf(data)
    try:
        if not 0 <= number < doc.page_count:
            raise ExtractError("That page is not in this PDF.")
        text, ocr_used, skipped = _pdf_page_text(doc[number], ocr_available())
    finally:
        doc.close()
    warnings = ["This page looks scanned, but OCR isn't set up on this server, so it was skipped."] if skipped else []
    return ExtractResult(text=text, pages=1, ocr_used=ocr_used, warnings=warnings)


def extract_pdf(data: bytes) -> ExtractResult:
    doc = open_pdf(data)
    result = ExtractResult(text="", pages=doc.page_count)
    can_ocr = ocr_available()
    skipped_scans = 0
    parts: list[str] = []

    for page in doc:
        text, ocr_used, skipped = _pdf_page_text(page, can_ocr)
        parts.append(text)
        result.ocr_used = result.ocr_used or ocr_used
        skipped_scans += skipped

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
    text, figures = _ocr_image_with_figures(image)
    warnings = [] if text.strip() else ["No text could be read from this photo. Try a sharper, well-lit photo."]
    return ExtractResult(text=text, pages=1, ocr_used=True, warnings=warnings, figures=figures)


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
