"""
bank_parser.py
--------------
Extracts structured fields from:
  1. GST portal screenshot (bank account details section)
  2. Cheque image (MICR line + printed account number)

Fields: account_number, bank_name, ifsc, branch_address
"""

from __future__ import annotations
import re
from typing import Optional
from utils import clean_value, normalise


# Account number: 9–18 digit sequence (Indian banks)
_ACCT_NUM = re.compile(r"\b(\d{9,18})\b")

# IFSC: 4 letters + 0 + 6 alphanumeric
_IFSC = re.compile(r"\b([A-Z]{4}0[A-Z0-9]{6})\b")

# Bank name from portal screenshot text
_BANK_NAME = re.compile(r"(HDFC BANK|SBI|ICICI BANK|AXIS BANK|PNB|KOTAK|CANARA|BOB)", re.IGNORECASE)


def extract_account_number(text: str) -> Optional[str]:
    nums = re.findall(r"\b\d{9,18}\b", text)
    nums = [n for n in nums if len(n) >= 10]  # drop pincodes etc.
    if not nums:
        return None
    return sorted(nums, key=len, reverse=True)[0]  # longest wins

import re
from typing import Optional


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

def extract_account_number_cheque(text: str):
    text = clean_ocr_text(text)
    text_upper = text.upper()

    # find IFSC first
    ifsc_match = re.search(r"[A-Z]{4}0[A-Z0-9]{6}", text_upper)

    if ifsc_match:
        # look around IFSC (this is key)
        start = max(0, ifsc_match.start() - 80)
        end = ifsc_match.end() + 80
        nearby = text[start:end]

        nums = re.findall(r"\d{10,18}", nearby)

        # prefer realistic account length
        for n in nums:
            if 11 <= len(n) <= 14:
                return n

    # fallback → longest realistic number
    nums = re.findall(r"\d{10,18}", text)

    if nums:
        return sorted(nums, key=lambda x: abs(len(x) - 12))[0]

    return None
    
def extract_ifsc(text: str) -> Optional[str]:
    m = _IFSC.search(text)
    return m.group(1) if m else None


def extract_bank_name(text: str) -> Optional[str]:
    m = _BANK_NAME.search(text)
    if m:
        return m.group(1).title()

    t = text.upper()
    if "AXIS" in t:
        return "Axis Bank"
    if "HDFC" in t:
        return "HDFC Bank"
    if "SBI" in t:
        return "State Bank of India"

    return None


def parse_bank_portal(raw_text: str) -> dict:
    """For GST portal screenshot (image → text via vision/OCR)."""
    text = normalise(raw_text)
    return {
        "account_number": extract_account_number(text),
        "bank_name":      extract_bank_name(text),
        "ifsc":           extract_ifsc(text),
    }


def parse_cheque(raw_text: str) -> dict:
    """For cheque image."""
    text = normalise(raw_text)
    return {
        "account_number": extract_account_number_cheque(text),
        "ifsc":           extract_ifsc(text),
        "bank_name":      extract_bank_name(text),
    }
