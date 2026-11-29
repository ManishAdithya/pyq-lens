"""Scanned PDFs must not be drawn at a size that crashes a 512 MB server.

Phone "image to PDF" apps make one point per photo pixel, so a WhatsApp photo
becomes a 1200x1600 pt page. Drawn at a fixed 250 dpi that was a 4167x5556 px
image, which peaked near 570 MB and took the Render server down (502).
These tests check the image handed to OCR, without running OCR.
"""

import io

import fitz
import pytest
from PIL import Image

from app import extract


@pytest.fixture
def seen(monkeypatch):
    sizes = []

    def fake_ocr(image):
        sizes.append(image.size)
        return "1. Explain paging. [5]"

    monkeypatch.setattr(extract, "_ocr_image", fake_ocr)
    monkeypatch.setattr(extract, "ocr_available", lambda: True)
    return sizes


def jpeg(size):
    buf = io.BytesIO()
    Image.new("RGB", size, "white").save(buf, "JPEG")
    return buf.getvalue()


def photo_pdf(size):
    """A photo saved as PDF the way phone apps do: page size = photo pixels."""
    doc = fitz.open()
    page = doc.new_page(width=size[0], height=size[1])
    page.insert_image(page.rect, stream=jpeg(size))
    return doc.tobytes()


def test_whatsapp_photo_pdf_is_read_at_the_photos_own_size(seen):
    extract.extract_pdf(photo_pdf((1200, 1600)))
    assert seen == [(1200, 1600)]


def test_camera_photo_pdf_is_shrunk_before_ocr(seen):
    extract.extract_pdf(photo_pdf((3000, 4000)))
    assert max(seen[0]) <= extract._MAX_SIDE


def test_scan_that_is_not_one_photo_is_drawn_no_larger_than_ocr_needs(seen):
    # Two images side by side: no single photo to take, so the page is drawn.
    doc = fitz.open()
    page = doc.new_page(width=3000, height=4000)
    page.insert_image(fitz.Rect(0, 0, 1500, 4000), stream=jpeg((600, 1600)))
    page.insert_image(fitz.Rect(1500, 0, 3000, 4000), stream=jpeg((600, 1600)))
    extract.extract_pdf(doc.tobytes())
    assert max(seen[0]) <= extract._MAX_SIDE


def test_a4_scan_is_drawn_at_the_size_ocr_works_at(seen):
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)  # A4 in points
    page.draw_rect(fitz.Rect(50, 50, 545, 400), color=(0, 0, 0), fill=(0.9, 0.9, 0.9))
    extract.extract_pdf(doc.tobytes())
    # 250 dpi would be 2067x2924, which OCR shrank to _MAX_SIDE anyway; now the
    # page is drawn at that size directly.
    width, height = seen[0]
    assert height == pytest.approx(extract._MAX_SIDE, abs=2)
    assert width == pytest.approx(extract._MAX_SIDE * 595 / 842, abs=2)
