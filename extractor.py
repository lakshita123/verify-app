"""
extractor.py
------------
Layer 1: Raw PDF text extraction.

Strategy:
  1. Attempt text-based extraction via pdfplumber (high fidelity layout awareness).
  2. If extracted text is below a meaningful threshold → classify as scanned PDF.
  3. Fallback to lightweight Tesseract OCR (via pytesseract) only when needed.

Design principle: extraction is DUMB — it just gets text out. Parsing logic lives elsewhere.
"""

from __future__ import annotations

import io
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import pytesseract

import pdfplumber

logger = logging.getLogger(__name__)


# Minimum characters per page to consider text-based (not scanned)
MIN_TEXT_CHARS_PER_PAGE = 80


pytesseract.pytesseract.tesseract_cmd = "/usr/bin/tesseract"

@dataclass
class ExtractionResult:
    """Holds raw extraction output and metadata."""
    pages: list[str] = field(default_factory=list)
    full_text: str = ""
    method: str = "unknown"           # "text" | "ocr"
    page_count: int = 0
    is_scanned: bool = False


def extract(source: str | Path | bytes) -> ExtractionResult:
    """
    Public entry point. Accepts a file path or raw bytes.
    Returns an ExtractionResult with all page text joined.
    """
    pdf_bytes = _load_bytes(source)
    result = _extract_text(pdf_bytes)

    if result.is_scanned:
        logger.warning("PDF appears scanned — falling back to OCR.")
        result = _extract_ocr(pdf_bytes)

    # Combine pages into a single normalised string for downstream parsers
    result.full_text = "\n".join(result.pages)
    return result


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _load_bytes(source: str | Path | bytes) -> bytes:
    if isinstance(source, (str, Path)):
        return Path(source).read_bytes()
    if isinstance(source, bytes):
        return source
    raise TypeError(f"Unsupported source type: {type(source)}")


def _extract_text(pdf_bytes: bytes) -> ExtractionResult:
    """
    Extract selectable text using pdfplumber.
    pdfplumber preserves spatial layout better than PyPDF2 and handles
    multi-column documents more gracefully than raw fitz text extraction.
    """
    pages: list[str] = []

    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            # extract_text() with layout=True preserves column structure
            text = page.extract_text(layout=True) or ""
            pages.append(text)

    page_count = len(pages)
    avg_chars = sum(len(p) for p in pages) / max(page_count, 1)
    is_scanned = avg_chars < MIN_TEXT_CHARS_PER_PAGE

    return ExtractionResult(
        pages=pages,
        method="text",
        page_count=page_count,
        is_scanned=is_scanned,
    )


def _extract_ocr(pdf_bytes: bytes) -> ExtractionResult:
    """
    Fallback OCR path — only invoked for scanned/image PDFs.
    Uses pdf2image + pytesseract (both lightweight, open-source).
    Raises ImportError with a helpful message if deps are missing.
    """
    try:
        import pytesseract
        from pdf2image import convert_from_bytes
        from PIL import Image
    except ImportError as exc:
        raise ImportError(
            "OCR fallback requires: pdf2image, pytesseract, Pillow.\n"
            "Install with: pip install pdf2image pytesseract Pillow\n"
            "Also install Tesseract binary: https://github.com/tesseract-ocr/tesseract"
        ) from exc

    images: list[Image.Image] = convert_from_bytes(pdf_bytes, dpi=300)
    pages: list[str] = []

    for img in images:
        text = pytesseract.image_to_string(img, lang="eng")
        pages.append(text)

    return ExtractionResult(
        pages=pages,
        method="ocr",
        page_count=len(pages),
        is_scanned=True,
    )

