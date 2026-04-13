"""
aadhaar_parser.py
-----------------
Extracts structured fields from Aadhaar card images (front face).

Source type: JPEG/PNG image → OCR via pytesseract
Fields: name, aadhaar_number, dob, gender

Since Aadhaar cards are physical card photos (not digital PDFs),
OCR is the correct and only approach here.
"""

from __future__ import annotations
import re
from typing import Optional
from utils import clean_value, normalise


# ---------------------------------------------------------------------------
# Compiled patterns
# ---------------------------------------------------------------------------

# Aadhaar number: 12 digits in groups of 4 (e.g., "8593 3539 5002")
_AADHAAR_NUM = re.compile(r"\b(\d{4}\s\d{4}\s\d{4})\b")

# DOB: DD/MM/YYYY format, often prefixed with "DOB:" or "जन्म तिथि"
_DOB = re.compile(r"(?:DOB|Date\s+of\s+Birth)[:\s/]+(\d{2}/\d{2}/\d{4})", re.IGNORECASE)

# Gender
_GENDER = re.compile(r"\b(Male|Female|Transgender|पुरुष|महिला)\b", re.IGNORECASE)

# Name: line after "Government of India" / before DOB line
# Typically appears as a capitalised line
_NAME_AFTER_GOI = re.compile(
    r"Government\s+of\s+India\s*\n+([A-Z][a-zA-Z\s]+?)(?=\n|जन्म|DOB)",
    re.IGNORECASE,
)
# Fallback: any proper-case name line near the top of OCR output
_NAME_GENERIC = re.compile(r"^([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)$", re.MULTILINE)


def extract_aadhaar_number(text: str) -> Optional[str]:
    match = _AADHAAR_NUM.search(text)
    if match:
        return match.group(1).replace(" ", "")  # store as 12-digit string
    return None


def extract_name(text: str) -> Optional[str]:
    # Try after Government of India line
    m = _NAME_AFTER_GOI.search(text)
    if m:
        return clean_value(m.group(1).strip())
    # Fallback: proper case name
    m = _NAME_GENERIC.search(text)
    if m:
        val = clean_value(m.group(1))
        # Exclude known non-name lines
        if val and val.lower() not in ("government of india", "india"):
            return val
    return None


def extract_dob(text: str) -> Optional[str]:
    m = _DOB.search(text)
    if m:
        return m.group(1)
    return None


def extract_gender(text: str) -> Optional[str]:
    m = _GENDER.search(text)
    if m:
        raw = m.group(1)
        mapping = {"पुरुष": "Male", "महिला": "Female"}
        return mapping.get(raw, raw.title())
    return None


def parse_aadhaar(raw_text: str) -> dict:
    text = normalise(raw_text)
    return {
        "aadhaar_number": extract_aadhaar_number(text),
        "name":           extract_name(text),
        "dob":            extract_dob(text),
        "gender":         extract_gender(text),
    }
