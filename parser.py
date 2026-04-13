"""
parser.py
---------
Layer 2: Structured field extraction from normalised raw text.

Design decisions:
  - Each field has its own dedicated function → easy to test, extend, or override.
  - Patterns are built once at module load time (compiled regex = fast).
  - Functions return Optional[str] — callers decide how to handle missing fields.
  - No field extraction depends on another field (avoids fragile pipelines).
  - Multiple fallback patterns per field → resilient to format variations.
"""

from __future__ import annotations

import re
from typing import Optional

from utils import (
    clean_value,
    labelled_pattern,
    normalise,
    normalise_address,
    normalise_gstin,
)


# ---------------------------------------------------------------------------
# Compiled patterns (built once at import time)
# ---------------------------------------------------------------------------

# GSTIN: 2-digit state code + 10-char PAN + 1 entity num + Z + 1 check digit
_GSTIN_BARE = re.compile(
    r"\b(\d{2}[A-Z]{5}\d{4}[A-Z]{1}[A-Z\d]{1}Z[A-Z\d]{1})\b",
    re.IGNORECASE,
)
_GSTIN_LABELLED = labelled_pattern(
    r"(?:GSTIN|GST(?:IN)?(?:\s+Number)?|Registration\s+Number)",
    r"([A-Z0-9\s]{14,17})",  # allow space artefacts, cleaned later
)

_LEGAL_NAME = [
    labelled_pattern(r"Legal\s+Name", r"([A-Z][A-Z\s]+?)(?=\n|Trade|$)"),
    re.compile(r"(?i)Legal\s*Name\s*[:\|]?\s*([A-Z][A-Z\s]+?)(?=\n|Trade|Constitution)", re.IGNORECASE),
]

_TRADE_NAME = [
    # Matches: "2. Trade Name, if any N R Trading Co"
    re.compile(r"(?i)(?:\d+\.\s*)?Trade\s+Name,?\s*if\s+any\s+(?!null)(.+?)(?=\n|Additional|Constitution|$)"),
    re.compile(r"(?i)Trade\s*Name\s*[:\|]?\s*(.+?)(?=\n|Additional|Constitution)", re.IGNORECASE),
]

_CONSTITUTION = [
    labelled_pattern(r"Constitution\s+of\s+Business", r"(.+?)(?=\n|Address|$)"),
    re.compile(r"(?i)Constitution\s+of\s+Business\s*[:\|]?\s*(.+?)(?=\n|Address)", re.IGNORECASE),
]

_ADDRESS = [
    # Real PDF format: "5. Address of Principal Place of   <value line 1>"
    #                  "Business                           <value line 2>"
    re.compile(
        r"(?i)(?:\d+\.\s*)?Address\s+of\s+Principal\s+Place\s+of\s+(?:Business\s+)?(.+?)(?=\n\s*\d+\s*\.|Date of Liability|Period of|$)",
        re.DOTALL,
    ),
    re.compile(
        r"(?i)(?:Principal\s+)?Place\s+of\s+Business\s+(.+?)(?=\n\s*\d+\s*\.|Date of Liability|Period of)",
        re.DOTALL,
    ),
]

# Status derived from period of validity / type of registration
_STATUS_CANCELLED = re.compile(r"(?i)\b(cancelled|suspended|inactive)\b")
_STATUS_ACTIVE_CLUE = re.compile(r"(?i)\b(regular|provisional|composition)\b")
_VALIDITY_TO = re.compile(r"(?i)To\s+(Not\s+Applicable|[\d/]+)")


# ---------------------------------------------------------------------------
# Field extractors
# ---------------------------------------------------------------------------

def extract_gstin(text: str) -> Optional[str]:
    """
    GSTIN is the most structured field — 15-char fixed format.
    Try the bare pattern first (most reliable), then labelled.
    """
    # Bare match is most reliable — GSTIN format is globally unique
    match = _GSTIN_BARE.search(text)
    if match:
        return normalise_gstin(match.group(1))

    # Fallback: labelled match (handles space artefacts in value)
    match = _GSTIN_LABELLED.search(text)
    if match:
        return normalise_gstin(match.group(1))

    return None


def extract_legal_name(text: str) -> Optional[str]:
    for pattern in _LEGAL_NAME:
        match = pattern.search(text)
        if match:
            value = clean_value(match.group(1))
            if value:
                return value.title()  # normalise casing: "IRSHAD ALI" → "Irshad Ali"
    return None


def extract_trade_name(text: str) -> Optional[str]:
    for pattern in _TRADE_NAME:
        match = pattern.search(text)
        if match:
            value = clean_value(match.group(1))
            if value:
                return value.strip()
    return None


def extract_constitution(text: str) -> Optional[str]:
    for pattern in _CONSTITUTION:
        match = pattern.search(text)
        if match:
            value = clean_value(match.group(1))
            if value:
                return value.strip()
    return None


def extract_address(text: str) -> Optional[str]:
    """
    Address is the trickiest field — it often spans multiple lines in the PDF.
    pdfplumber layout mode collapses them; we do further normalisation here.
    """
    for pattern in _ADDRESS:
        match = pattern.search(text, re.DOTALL)
        if match:
            raw = match.group(1)
            # Remove label bleed: "Business" word at start of continuation line
            raw = re.sub(r"\bBusiness\b", "", raw)
            value = clean_value(normalise_address(raw))
            if value:
                return value
    return None


def extract_status(text: str) -> str:
    """
    GST certificates don't always have an explicit 'Status' field.
    Derive it from:
      1. Explicit cancelled/suspended keyword
      2. Period of validity 'To' field — "Not Applicable" = Active
      3. Type of Registration field
    Default to 'Active' if the certificate is present and not cancelled.
    """
    # Explicit cancellation
    if _STATUS_CANCELLED.search(text):
        return "Cancelled"

    # Validity check
    match = _VALIDITY_TO.search(text)
    if match:
        to_value = match.group(1).strip()
        if "not applicable" in to_value.lower():
            return "Active"
        # If there's a date, the registration may have ended — could be expired
        # but we conservatively return 'Active' unless we see 'cancelled'
        return "Active"

    # Registration type as a proxy
    if _STATUS_ACTIVE_CLUE.search(text):
        return "Active"

    return "Active"  # GST cert presence implies active by default


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

def parse(raw_text: str) -> dict:
    """
    Run all extractors on normalised text and return a clean dict.
    """
    text = normalise(raw_text)

    return {
        "gstin":          extract_gstin(text),
        "legal_name":     extract_legal_name(text),
        "trade_name":     extract_trade_name(text),
        "constitution":   extract_constitution(text),
        "status":         extract_status(text),
        "address":        extract_address(text),
    }


# ---------------------------------------------------------------------------
# Additional places of business (Annexure A)
# ---------------------------------------------------------------------------

_ADD_PLACES_COUNT = re.compile(
    r"Total\s+Number\s+of\s+Additional\s+Places\s+of\s+Business\s+in\s+the\s+State\s+(\d+)",
    re.IGNORECASE,
)


def extract_additional_places_count(text: str) -> int:
    m = _ADD_PLACES_COUNT.search(text)
    return int(m.group(1)) if m else 0


def parse_full(raw_text: str) -> dict:
    """Extended parse including additional places count."""
    base = parse(raw_text)
    text = normalise(raw_text)
    base["additional_places_count"] = extract_additional_places_count(text)
    return base
