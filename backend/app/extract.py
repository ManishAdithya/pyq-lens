"""Turn an uploaded file (PDF, image or text) into plain text.

Digital PDFs are read directly. Pages with no text layer (scans, phone
photos saved as PDF) fall back to Tesseract OCR when it is installed.
"""

from __future__ import annotations

import io
import shutil
from dataclasses import dataclass, field

import fitz  # PyMuPDF

from .config import TESSERACT_CMD

# A page with fewer real characters than this is treated as a scan.
_MIN_TEXT_CHARS = 40


@dataclass
class ExtractResult:
    text: str
    pages: int = 0
    ocr_used: bool = False
    warnings: list[str] = field(default_factory=list)


class ExtractError(ValueError):
    pass


def ocr_available() -> bool:
    try:
        import pytesseract  # noqa: F401
    except ImportError:
        return False
    if TESSERACT_CMD:
        return True
    return shutil.which("tesseract") is not None


def _ocr_image(image) -> str:
    import pytesseract

    if TESSERACT_CMD:
        pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD
    # psm 6 = "a single uniform block of text"; works best on exam papers.
    return pytesseract.image_to_string(image, config="--psm 6")


def _ocr_page(page: "fitz.Page") -> str:
    from PIL import Image

    pix = page.get_pixmap(dpi=300, colorspace=fitz.csGRAY)
    image = Image.frombytes("L", (pix.width, pix.height), pix.samples)
    return _ocr_image(image)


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
            f"{skipped_scans} page(s) look scanned but OCR (Tesseract) is not installed, "
            "so they were skipped. Install Tesseract or use the Docker image."
        )
    result.text = "\n".join(parts)
    return result


def extract_image(data: bytes) -> ExtractResult:
    if not ocr_available():
        raise ExtractError("Image uploads need OCR, but Tesseract is not installed on the server.")
    from PIL import Image

    try:
        image = Image.open(io.BytesIO(data))
    except Exception as exc:
        raise ExtractError("This file could not be opened as an image.") from exc
    return ExtractResult(text=_ocr_image(image.convert("L")), pages=1, ocr_used=True)


def extract_file(filename: str, data: bytes) -> ExtractResult:
    name = filename.lower()
    if name.endswith(".pdf") or data[:5] == b"%PDF-":
        return extract_pdf(data)
    if name.endswith((".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp")):
        return extract_image(data)
    if name.endswith((".txt", ".md")):
        return ExtractResult(text=data.decode("utf-8", errors="replace"), pages=1)
    raise ExtractError("Unsupported file type. Upload a PDF, an image, or a .txt file.")
