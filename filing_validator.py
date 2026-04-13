"""
filing_validator.py
-------------------
Validates GST return filing frequency from portal screenshots.

Rule: If frequency is "Quarterly" → REJECT application.
      If frequency is "Monthly"   → ACCEPT / pass.

This is a business rule for KYC/onboarding workflows where
quarterly filers may be treated differently.
"""

from __future__ import annotations
import re
from typing import Literal


_QUARTERLY = re.compile(r"\bQuarterly\b", re.IGNORECASE)
_MONTHLY   = re.compile(r"\bMonthly\b",   re.IGNORECASE)
_GSTIN_IN_TEXT = re.compile(r"\b(\d{2}[A-Z]{5}\d{4}[A-Z]{1}[A-Z\d]{1}Z[A-Z\d]{1})\b")


FilingDecision = Literal["ACCEPT", "REJECT", "UNKNOWN"]


def parse_filing_frequency(raw_text: str) -> dict:
    """
    Returns filing frequency info and a clear accept/reject decision.

    Args:
        raw_text: OCR/extracted text from the GST filing frequency screenshot.

    Returns:
        {
          "gstin": str | None,
          "frequencies_found": list[str],
          "decision": "ACCEPT" | "REJECT" | "UNKNOWN",
          "reason": str
        }
    """
    has_quarterly = bool(_QUARTERLY.search(raw_text))
    has_monthly   = bool(_MONTHLY.search(raw_text))

    # Extract GSTIN if present in the screenshot
    gstin_match = _GSTIN_IN_TEXT.search(raw_text)
    gstin = gstin_match.group(1) if gstin_match else None

    frequencies: list[str] = []
    if has_quarterly:
        frequencies.append("Quarterly")
    if has_monthly:
        frequencies.append("Monthly")

    if has_quarterly:
        decision: FilingDecision = "REJECT"
        reason = "Taxpayer files GST returns quarterly — does not meet monthly filing requirement."
    elif has_monthly:
        decision = "ACCEPT"
        reason = "Taxpayer files GST returns monthly — meets filing frequency requirement."
    else:
        decision = "UNKNOWN"
        reason = "Could not determine filing frequency from the provided document."

    return {
        "gstin":              gstin,
        "frequencies_found":  frequencies,
        "decision":           decision,
        "reason":             reason,
    }
