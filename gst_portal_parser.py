import re
from utils import normalise

def clean_gstin(gstin):
    if gstin:
        gstin = gstin.replace("O", "0") if gstin else gstin
        return gstin.replace("O", "0")
    return gstin


def clean_name(name):
    if not name:
        return name

    name = name.replace("\n", " ").strip()
    name = re.sub(r"\b[A-Z]\b$", "", name).strip()

    return name.title()


def parse_gst_portal_pdf(text: str) -> dict:
    text = normalise(text)
    text_upper = text.upper()

    # GSTIN
    gstin = re.search(r"\b[A-Z0-9]{15}\b", text)
    #gstin = gstin.group(0) if gstin else None
    gstin = clean_gstin(gstin.group(0)) if gstin else None
    
    # Legal Name
    name = re.search(r"Legal Name of Business\s+([A-Z\s]+)", text)
    legal_name = name.group(1).strip().title() if name else None

    # Trade Name
    trade = re.search(r"Trade Name\s+(.+)", text)
    trade_name = trade.group(1).strip() if trade else None

    # Constitution
    match = re.search(r"Constitution of Business\s+([A-Za-z\s]+)", text)

    constitution = (
        match.group(1).split("\n")[0].strip()
        if match else None
    )

    # Status
    status = "Active" if "ACTIVE" in text_upper else None

    # Address
    address_match = re.search(r"Principal Place of Business\s+(.+)", text)
    address = address_match.group(1).strip() if address_match else None

    # 🔥 Aadhaar Authenticated
    aadhaar_auth = None
    match = re.search(r"Aadhaar Authenticated\?\s*(Yes|No)", text, re.I)
    if match:
        aadhaar_auth = match.group(1).lower() == "yes"

    # 🔥 eKYC Verified
    ekyc = None
    match = re.search(r"e-?KYC Verified\?\s*(Yes|No)", text, re.I)
    if match:
        ekyc = match.group(1).lower() == "yes"

    taxpayer_type = None

    # find position of keyword
    idx = text.lower().find("taxpayer type")

    if idx != -1:
        # take nearby text window
        snippet = text[idx: idx + 100]

        # extract word like Regular / Composition
        match = re.search(r"(Regular|Composition|Casual|Non[-\s]?Resident)", snippet, re.I)

        if match:
            taxpayer_type = match.group(1).title()
        #taxpayer_type = taxpayer.group(1).strip() 

    # 🔥 HSN Codes (filtered)
    # 🔥 Extract ONLY from "Dealing in Goods and Services" section
    hsn_codes = []

    section = re.search(r"Dealing In Goods and Services(.+?)HSN:", text, re.S)

    if section:
        block = section.group(1)

        codes = re.findall(r"\b\d{4,8}\b", block)

        # remove duplicates
        hsn_codes = list(set(codes))

    # 🔥 Filing dates (basic extraction)
    dates = re.findall(r"\b\d{2}/\d{2}/\d{4}\b", text)

    # =========================
    # GSTR3B DATES
    # =========================
    gstr3b_dates = []

    section_3b = re.search(r"Filing details for GSTR3B(.+?)Filing details for GSTR-1/IFF", text, re.S)

    if section_3b:
        block = section_3b.group(1)
        gstr3b_dates = re.findall(r"\b\d{2}/\d{2}/\d{4}\b", block)


    # =========================
    # GSTR1 / IFF DATES
    # =========================
    gstr1_ff_dates = []

    section_1ff = re.search(r"Filing details for GSTR-1/IFF(.+)", text, re.S)

    if section_1ff:
        block = section_1ff.group(1)
        gstr1_ff_dates = re.findall(r"\b\d{2}/\d{2}/\d{4}\b", block)

    return {
        "gstin": gstin,
        "legal_name": legal_name,
        "trade_name": trade_name,
        "constitution": constitution,
        "status": status,
        "address": address,
        "aadhaar_authenticated": aadhaar_auth,
        "ekyc_verified": ekyc,
        "taxpayer_type": taxpayer_type,
        "hsn_codes": hsn_codes,
        "gstr3b_dates": gstr3b_dates,
        "gstr1_ff_dates": gstr1_ff_dates
    }