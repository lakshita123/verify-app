"""
pan_parser.py
-------------
Extracts structured fields from PAN card images.

Source type: JPEG/PNG image → OCR
Fields: pan_number, name, fathers_name, dob
"""

from __future__ import annotations
import re
from typing import Optional
from utils import clean_value, normalise


# PAN: 5 letters + 4 digits + 1 letter (e.g., CDUPD1114R)
_PAN_NUM = re.compile(r"\b([A-Z]{5}\d{4}[A-Z])\b")

# Name: line after "Permanent Account Number Card" label
_NAME = re.compile(
    r"(?:Name|नाम)\s*\n?\s*([A-Z][A-Z\s]+?)(?=\n|Father|पिता|Date|$)",
    re.IGNORECASE,
)

# Father's name: line after "Father's Name"
_FATHERS_NAME = re.compile(
    r"(?:Father'?s?\s+Name|पिता\s*का\s*नाम)\s*\n?\s*([A-Z][A-Z\s]+?)(?=\n|Date|$)",
    re.IGNORECASE,
)

# DOB: DD/MM/YYYY
_DOB = re.compile(r"(?:Date\s+of\s+Birth|जन्म\s*तिथि)[:\s/]*(\d{2}/\d{2}/\d{4})", re.IGNORECASE)


def extract_pan_number(text: str):
    text = clean_ocr_text(text).upper()

    match = re.search(r"[A-Z]{5}\d{4}[A-Z]", text)

    return match.group(0) if match else None



def clean_ocr_text(text: str) -> str:
    # fix common OCR mistakes
    text = text.replace("O", "0")
    text = text.replace("I", "1")
    text = text.replace("|", "I")

    # remove weird symbols
    text = re.sub(r"[^\w\s/:-]", " ", text)

    # normalize spaces
    text = re.sub(r"\s+", " ", text)

    return text.strip()

def extract_name(text: str):
    lines = [l.strip() for l in text.splitlines() if l.strip()]

    for line in lines:
        l = line.strip()

        # ❌ reject if digits present
        if any(c.isdigit() for c in l):
            continue

        # ❌ reject OCR garbage
        if not re.match(r"^[A-Za-z\s]+$", l):
            continue

        # ❌ reject known junk
        if any(x in l.upper() for x in [
            "INCOME", "TAX", "DEPARTMENT",
            "GOVT", "INDIA", "ACCOUNT"
        ]):
            continue

        # ❌ reject weak names
        words = l.split()
        if len(words) < 2:
            continue

        return l.title()

    return None
    
    
def extract_pan_name(text: str):
    text = clean_ocr_text(text)
    lines = text.split(" ")

    # rebuild possible names
    words = [w for w in lines if w.isalpha()]

    if len(words) >= 2:
        return " ".join(words[:2]).title()

    return None

def extract_fathers_name(text: str) -> Optional[str]:
    m = _FATHERS_NAME.search(text)
    if m:
        return clean_value(m.group(1).strip().title())
    return None


def extract_dob(text: str) -> Optional[str]:
    m = _DOB.search(text)
    return m.group(1) if m else None


def parse_pan(raw_text: str) -> dict:
    text = normalise(raw_text)
    #print(text)
    return {
        "pan_number":    extract_pan_number(text),
        "name":          extract_pan_name(text),
        "fathers_name":  extract_fathers_name(text),
        "dob":           extract_dob(text),
    }
