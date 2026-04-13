"""
utils.py
--------
Stateless text-processing utilities.

These functions normalise raw PDF text before regex parsing.
Keeping them here prevents code duplication and makes each
transformation easy to unit-test in isolation.
"""

from __future__ import annotations

import re
import unicodedata


# ---------------------------------------------------------------------------
# Text normalisation
# ---------------------------------------------------------------------------

def normalise(text: str) -> str:
    """
    Full normalisation pipeline applied before any regex parsing.

    Steps:
      1. Unicode NFKC — collapses ligatures, normalises whitespace chars.
      2. Replace exotic whitespace (tabs, non-breaking spaces) with regular space.
      3. Collapse runs of spaces within a line (but preserve newlines).
      4. Strip trailing/leading whitespace per line.
      5. Collapse 3+ consecutive blank lines to 2.
    """
    # Step 1: Unicode normalisation
    text = unicodedata.normalize("NFKC", text)

    # Step 2: Exotic whitespace → regular space (preserve \n)
    text = re.sub(r"[^\S\n]", " ", text)

    # Step 3: Collapse intra-line spaces
    text = re.sub(r" {2,}", " ", text)

    # Step 4: Strip each line
    lines = [line.strip() for line in text.splitlines()]

    # Step 5: Collapse excess blank lines
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))

    return text.strip()


def flatten_lines(text: str) -> str:
    """
    Collapse multi-line values into single lines by joining lines that
    do NOT start a new labelled field.

    Useful for address fields that span multiple lines in the PDF.
    """
    # If a line starts with a digit+dot+space (field label), it's a new section
    lines = text.splitlines()
    result: list[str] = []
    for line in lines:
        if result and not re.match(r"^\d+\.", line.strip()):
            # Continuation of the previous line
            result[-1] = result[-1] + " " + line.strip()
        else:
            result.append(line)
    return "\n".join(result)


# ---------------------------------------------------------------------------
# Value cleaning helpers
# ---------------------------------------------------------------------------

def clean_value(value: str | None) -> str | None:
    """Strip a captured regex group and return None if empty/null placeholder."""
    if value is None:
        return None
    value = value.strip()
    # GST certificates sometimes literally print "null" or "N/A" for empty fields
    if value.lower() in ("null", "n/a", "na", "none", "-", ""):
        return None
    return value


def normalise_gstin(raw: str) -> str:
    """
    GSTIN is a 15-character alphanumeric code.
    Remove spaces/special chars that may appear due to PDF spacing artefacts.
    """
    return re.sub(r"[^A-Z0-9]", "", raw.upper())


def normalise_address(raw: str) -> str:
    """
    Collapse internal whitespace in address strings and fix common
    punctuation artefacts from pdfplumber layout mode.
    """
    # Remove duplicate commas/periods
    address = re.sub(r"[,\.]{2,}", ",", raw)
    # Collapse whitespace
    address = re.sub(r"\s+", " ", address)
    return address.strip().strip(",").strip()


# ---------------------------------------------------------------------------
# Regex building helpers
# ---------------------------------------------------------------------------

def labelled_pattern(label: str, value_pattern: str = r"(.+?)") -> re.Pattern:
    """
    Build a regex that matches a labelled field in GST certificate format.

    The label may be separated from its value by:
      - colon + optional spaces
      - tab characters
      - multiple spaces
      - a table cell boundary (represented by varying whitespace in pdfplumber)

    Example input line:
      "1. Legal Name          IRSHAD ALI"
      "Legal Name : IRSHAD ALI"
    """
    escaped = re.escape(label)
    pattern = (
        rf"(?i){escaped}"        # label (case-insensitive)
        rf"[\s:|\t]+"            # separator: spaces / colon / pipe / tab
        rf"{value_pattern}"      # captured value
    )
    return re.compile(pattern, re.IGNORECASE)
