import re
from utils import normalise

def parse_gstr1(text: str) -> dict:
    text = normalise(text)

    gstin = re.search(r"\b\d{2}[A-Z]{5}\d{4}[A-Z0-9]Z[A-Z0-9]\b", text)
    name  = re.search(r"Legal name.*?\s([A-Z\s]+)", text)

    return {
        "type": "GSTR1",
        "gstin": gstin.group(0) if gstin else None,
        "legal_name": name.group(1).strip() if name else None,
    }