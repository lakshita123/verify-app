"""
geotag_parser.py
----------------
Extracts structured location data from GPS Map Camera / geo-tagged images.

These images have an overlay text block containing:
  - City / State / Country
  - Plus code (e.g., G8r6+36c)
  - Full address
  - Latitude / Longitude
  - Timestamp (date + time + timezone)

Source: image → vision/OCR text
"""

from __future__ import annotations
import re
from typing import Optional
from utils import clean_value, normalise


# Latitude / Longitude: "Lat 28.539992° Long 77.310443°"
_LAT  = re.compile(r"Lat\s+([\d.]+)°?", re.IGNORECASE)
_LONG = re.compile(r"Long\s+([\d.]+)°?", re.IGNORECASE)

# Timestamp: "17/09/2025 02:10 PM GMT +05:30"
_TIMESTAMP = re.compile(
    r"(\d{2}/\d{2}/\d{4})\s+(\d{2}:\d{2}\s+[AP]M)\s+(GMT\s*[+-]\d{2}:\d{2})",
    re.IGNORECASE,
)

# Plus code: e.g., "G8r6+36c"
_PLUS_CODE = re.compile(r"\b([A-Z0-9]{4}\+[A-Z0-9]{2,4})\b", re.IGNORECASE)

# City / State line (first prominent line in overlay)
_LOCATION_HEADER = re.compile(r"^([A-Z][a-zA-Z\s]+,\s*[A-Z][a-zA-Z\s]+,\s*[A-Z][a-zA-Z\s]+)$", re.MULTILINE)


def extract_coordinates(text: str) -> dict:
    lat = _LAT.search(text)
    lon = _LONG.search(text)
    return {
        "latitude":  float(lat.group(1)) if lat else None,
        "longitude": float(lon.group(1)) if lon else None,
    }


def extract_timestamp(text: str) -> Optional[str]:
    m = _TIMESTAMP.search(text)
    if m:
        return f"{m.group(1)} {m.group(2)} {m.group(3)}"
    return None


def extract_plus_code(text: str) -> Optional[str]:
    m = _PLUS_CODE.search(text)
    return m.group(1) if m else None


def extract_location_header(text: str) -> Optional[str]:
    m = _LOCATION_HEADER.search(text)
    return clean_value(m.group(1)) if m else None


def parse_geotag(raw_text: str) -> dict:
    text = normalise(raw_text)
    coords = extract_coordinates(text)

    return {
        "location":   extract_location_header(text),
        "latitude":   coords["latitude"],
        "longitude":  coords["longitude"],
        "plus_code":  extract_plus_code(text),
        "timestamp":  extract_timestamp(text),
        "raw_address": None,  # populated from full address lines if available
    }
