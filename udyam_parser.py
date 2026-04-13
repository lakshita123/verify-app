import re
from utils import normalise


def clean_enterprise_name(name):
    if not name:
        return name

    # remove newlines
    name = name.replace("\n", " ")

    # remove trailing small junk words like Sn, T, etc.
    name = re.sub(r"\b[A-Za-z]{1,2}\b$", "", name)

    # remove multiple spaces
    name = re.sub(r"\s+", " ", name)

    return name.strip().title()

def clean_text(val):
    if not val:
        return val
    val = re.sub(r"\s+", " ", val)
    return val.strip().title()


def parse_udyam(text: str) -> dict:
    text = normalise(text)
    text_upper = text.upper()

    lines = [l.strip() for l in text.splitlines() if l.strip()]

    # =========================
    # NAME (LINE BASED)
    # =========================
    enterprise_name = None

    # 1. STRICT REGEX (BEST)
    match = re.search(r"NAME OF ENTERPRISE\s+([A-Z\s]{3,})", text)

    if match:
        candidate = match.group(1).strip()

        # remove garbage words
        if "CLASSIFICATION" not in candidate and "SNO" not in candidate:
            enterprise_name = clean_enterprise_name(candidate) 


    # 2. FALLBACK (LINE BASED CLEAN)
    if not enterprise_name:
        lines = [l.strip() for l in text.splitlines() if l.strip()]

        for i, line in enumerate(lines):
            if "NAME OF ENTERPRISE" in line:
                if i + 1 < len(lines):
                    candidate = lines[i + 1]

                    # filter invalid rows
                    if (
                        "SNO" not in candidate.upper()
                        and "CLASSIFICATION" not in candidate.upper()
                        and len(candidate) < 40
                    ):
                        enterprise_name = clean_enterprise_name(candidate)
                        break

    # =========================
    # CLASSIFICATION
    # =========================
    classification = None
    for line in lines:
        if "MICRO" in line:
            classification = "Micro"
            break

    # =========================
    # ADDRESS (CONTROLLED)
    # =========================
    pincode = None
    city = None
    state = None
    village = None

    pin_match = re.search(r"\b\d{6}\b", text)
    if pin_match:
        pincode = pin_match.group(0)

    for line in lines:
        if "CITY" in line.upper() and not city:
            parts = line.split()
            city = clean_text(parts[-1])

        if "STATE" in line.upper() and not state:
            state = clean_text(line.replace("STATE", ""))

        if "VILLAGE" in line.upper() and not village:
            village = clean_text(line.replace("Village/Town", ""))

    # =========================
    # 🔥 BANK DETAILS (VERY IMPORTANT FIX)
    # =========================
    account_number = None
    ifsc = None
    bank_name = None

    # extract account number (most reliable)
    acc_match = re.search(r"\b\d{12,18}\b", text)
    if acc_match:
        account_number = acc_match.group(0)

    # IFSC
    ifsc_match = re.search(r"\b[A-Z]{4}0[A-Z0-9]{6}\b", text)
    if ifsc_match:
        ifsc = ifsc_match.group(0)

    # Bank name
    if "AXIS BANK" in text_upper:
        bank_name = "Axis Bank"

    return {
        "enterprise_name": enterprise_name,
        "classification": classification,
        "pincode": pincode,
        "village": village,
        "city": city,
        "state": state,
        "bank_name": bank_name,
        "ifsc": ifsc,
        "account_number": account_number
    }