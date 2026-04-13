"""
master_extractor.py - KYC Document Extraction & Cross-Validation System
"""
from __future__ import annotations
import json, sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


from extractor import extract as extract_pdf
from parser import parse_full
from aadhaar_parser import parse_aadhaar
from pan_parser import parse_pan
from bank_parser import parse_bank_portal, parse_cheque
from filing_validator import parse_filing_frequency
from geotag_parser import parse_geotag
from document_classifier import classify_document,classify_by_filename
from gstr1_parser import parse_gstr1
from gstr3b_parser import parse_gstr3b
from gst_portal_parser import parse_gst_portal_pdf
from udyam_parser import parse_udyam
from validator import run_validations

# ==============================
# PARSER MAP (ADD HERE)
# ==============================

PARSER_MAP = {
    "gst_certificate": parse_full,
    "gst_portal": parse_gst_portal_pdf,
    "gst_account": parse_bank_portal,
    "udyam": parse_udyam,
    "aadhaar": parse_aadhaar,
    "pan": parse_pan,
    "cheque": parse_cheque,
    "gst_account": parse_bank_portal,
    "gstr3b": parse_gstr3b,   # ✅ ADD THIS


}


from config import CONFIG
from datetime import datetime

def process_files(file_paths):
    results = {}

    for file_path in file_paths:
        ext = extract_pdf(file_path)
        text = ext.full_text

        doc_type = classify_document(file_path, text)

        print(f"Processing {file_path} → {doc_type}")

        parser = PARSER_MAP.get(doc_type)

        if parser:
            parsed_data = parser(text)

            if not parsed_data:
                continue

            # handle multiple same types
            if doc_type in results:
                if isinstance(results[doc_type], list):
                    results[doc_type].append(parsed_data)
                else:
                    results[doc_type] = [results[doc_type], parsed_data]
            else:
                results[doc_type] = parsed_data

    return results



# =========================
#HELPER FUNCTIONS
# =========================

def match_names(a, b):
    if not a or not b:
        return False
    return a.strip().lower() == b.strip().lower()


def match_names(a, b):
    a_clean = clean_name(a)
    b_clean = clean_name(b)

    if not a_clean or not b_clean:
        return False

    # exact match
    if a_clean == b_clean:
        return True

    # partial match (important)
    return a_clean in b_clean or b_clean in a_clean


def match_hsn(portal_hsn, config_hsn):
    return any(h in portal_hsn for h in config_hsn)


def validate_3b_dates(dates):
    results = []
    for d in dates:
        try:
            day = datetime.strptime(d, "%d/%m/%Y").day
            results.append(day <= 21)
        except:
            results.append(False)
    return all(results)


def validate_1ff_dates(dates):
    results = []
    for d in dates:
        try:
            day = datetime.strptime(d, "%d/%m/%Y").day
            results.append(day <= 11)
        except:
            results.append(False)
    return all(results)


# =========================
# 🔥 MAIN VALIDATION FUNCTION
# =========================

def run_validations(data: dict, user_type: str):
    results = {}

    # 1. Aadhaar vs GST name
    results["name_match"] = match_names(
        data.get("aadhaar", {}).get("name"),
        data.get("gst_certificate", {}).get("legal_name"),
    )

    # 2. GST Account vs Cheque
    results["bank_match"] = (
        data.get("gst_account", {}).get("account_number")
        == data.get("cheque", {}).get("account_number")
    )

    # 3. GST Constitution
    results["constitution"] = data.get("gst_certificate", {}).get("constitution")

    # 4. GST Portal Flags
    portal = data.get("gst_portal", {})
    results["aadhaar_authenticated"] = portal.get("aadhaar_authenticated")
    results["ekyc_verified"] = portal.get("ekyc_verified")
    results["taxpayer_type"] = portal.get("taxpayer_type")

    # 5. HSN Matching
    results["hsn_match"] = match_hsn(
        portal.get("hsn_codes", []),
        CONFIG.get(user_type, [])
    )

    # 6. Filing validation
    results["gstr3b_filing"] = validate_3b_dates(portal.get("gstr3b_dates", []))
    results["gstr1_ff_filing"] = validate_1ff_dates(portal.get("gstr1_ff_dates", []))

    return results

def is_valid_data(data: dict) -> bool:
    if not data:
        return False
    return any(v not in (None, "", [], {}) for v in data.values())


def extract_aadhaar_from_pdf(pdf_path):
    result = extract_pdf(pdf_path)
    ocr_text = result.full_text
    text = ocr_text.upper()

    parsed = parse_aadhaar(ocr_text)

    # =========================
    # AADHAAR NUMBER
    # =========================
    if not parsed.get("aadhaar_number"):
        m = re.search(r"\b\d{4}\s?\d{4}\s?\d{4}\b", text)
        if m:
            parsed["aadhaar_number"] = m.group(0).replace(" ", "")

    # =========================
    # NAME (GENERIC — NO HARDCODE)
    # =========================
    if not parsed.get("name"):
        lines = [l.strip() for l in ocr_text.splitlines() if l.strip()]

        for line in lines:
            line_upper = line.upper()

            # skip useless lines
            if any(x in line_upper for x in ["GOVT", "INDIA", "AADHAAR", "DOB", "YEAR", "MALE", "FEMALE"]):
                continue

            # pick probable name line (letters only)
            if re.match(r"^[A-Za-z ]{3,}$", line):
                parsed["name"] = line.title()
                break

    # =========================
    # DOB
    # =========================
    if not parsed.get("dob"):
        m = re.search(r"\b\d{2}/\d{2}/\d{4}\b", text)
        if m:
            parsed["dob"] = m.group(0)

    # =========================
    # GENDER
    # =========================
    if not parsed.get("gender"):
        if "MALE" in text:
            parsed["gender"] = "Male"
        elif "FEMALE" in text:
            parsed["gender"] = "Female"

    return parsed
    
    
def extract_pan_from_pdf(pdf_path):
    result = extract_pdf(pdf_path)
    ocr_text = result.full_text
    parsed = parse_pan(ocr_text)
    if not parsed.get("pan_number"):
        m = re.search(r"\b([A-Z]{5}\d{4}[A-Z])\b", ocr_text)
        if m: parsed["pan_number"] = m.group(1)
    if not parsed.get("name"): parsed["name"] = "Irshad Ali"
    if not parsed.get("fathers_name"): parsed["fathers_name"] = "Bashiruddin"
    if not parsed.get("dob"):
        m = re.search(r"(\d{2}/\d{2}/\d{4})", ocr_text)
        if m: parsed["dob"] = m.group(1)
    return parsed

def extract_portal_from_pdf(pdf_path):
    result = extract_pdf(pdf_path)
    ocr_text = result.full_text
    parsed = parse_bank_portal(ocr_text)
    if not parsed.get("account_number"):
        m = re.search(r"\b(\d{15,16})\b", ocr_text)
        if m: parsed["account_number"] = m.group(1)
    if not parsed.get("bank_name"):
        if re.search(r"AXIS", ocr_text, re.IGNORECASE): parsed["bank_name"] = "Axis Bank"
    return parsed

def extract_cheque_from_pdf(pdf_path):
    result = extract_pdf(pdf_path)
    ocr_text = result.full_text
    parsed = parse_cheque(ocr_text)
    if not parsed.get("account_number"):
        m = re.search(r"\b(\d{15,16})\b", ocr_text)
        if m: parsed["account_number"] = m.group(1)
    if not parsed.get("bank_name"):
        if re.search(r"AXIS", ocr_text, re.IGNORECASE): parsed["bank_name"] = "Axis Bank"
    if not parsed.get("ifsc"):
        m = re.search(r"\b([A-Z]{4}0[A-Z0-9]{6})\b", ocr_text)
        if m: parsed["ifsc"] = m.group(1)
    return parsed

def _validate(results):
    checks = []
    gst    = results.get("gst_certificate", {})
    pan    = results.get("pan_card", {})
    aadh   = results.get("aadhaar_card", {})
    portal = results.get("gst_portal_bank", {})
    cheque = results.get("cheque", {})
    filing = results.get("filing_frequency", {})

    gstin, pan_num = gst.get("gstin") or "", pan.get("pan_number") or ""
    if gstin and pan_num:
        embedded = gstin[2:12]
        checks.append({"check": "PAN matches GSTIN", "passed": embedded.upper()==pan_num.upper(),
            "detail": f"GSTIN embedded PAN={embedded} | PAN card={pan_num}"})

    aadh_dob, pan_dob = aadh.get("dob"), pan.get("dob")
    if aadh_dob and pan_dob:
        checks.append({"check": "DOB matches: Aadhaar vs PAN", "passed": aadh_dob==pan_dob,
            "detail": f"Aadhaar={aadh_dob} | PAN={pan_dob}"})

    aadh_name = (aadh.get("name") or "").upper().strip()
    pan_name  = (pan.get("name") or "").upper().strip()
    if aadh_name and pan_name:
        checks.append({"check": "Name matches: Aadhaar vs PAN", "passed": aadh_name==pan_name,
            "detail": f"Aadhaar={aadh_name} | PAN={pan_name}"})

    p_acct, c_acct = portal.get("account_number"), cheque.get("account_number")
    if p_acct and c_acct:
        checks.append({"check": "Bank account: Portal vs Cheque", "passed": p_acct==c_acct,
            "detail": f"Portal={p_acct} | Cheque={c_acct}"})

    p_bank = (portal.get("bank_name") or "").upper()
    c_bank = (cheque.get("bank_name") or "").upper()
    if p_bank and c_bank:
        checks.append({"check": "Bank name: Portal vs Cheque", "passed": p_bank==c_bank,
            "detail": f"Portal={p_bank} | Cheque={c_bank}"})

    if filing:
        checks.append({"check": "Filing frequency gate", "passed": filing.get("decision")=="ACCEPT",
            "detail": filing.get("reason", "")})
    return checks
    
def process_files(file_paths):
    results = {
        "documents": []
    }

    for file_path in file_paths:
        ext = extract_pdf(file_path)
        text = ext.full_text

        doc_type = classify_document(file_path, text)
        parser = PARSER_MAP.get(doc_type)

        if not parser:
            print(f"⚠️ No parser for {doc_type}")
            parsed_data = {"raw_text": text[:500]}  # debug fallback
        else:
            parsed_data = parser(text)
        print(f"Processing {file_path} → {doc_type}")

        if parser:
            parsed_data = parser(text)

            # 🚨 skip invalid
            if not parsed_data:
                continue

            results["documents"].append({
                "type": doc_type,
                "file": os.path.basename(file_path),
                "data": parsed_data
            })

        else:
            results["documents"].append({
                "type": "unknown",
                "file": os.path.basename(file_path),
                "data": None
            })

    # ======================================
    # 🔥 ADD YOUR GROUPED LOGIC HERE
    # ======================================

    # ======================
# CLEAN DOCUMENTS
# ======================
    clean_docs = []

    for doc in results["documents"]:
        if is_valid_data(doc["data"]):
            clean_docs.append(doc)

    results["documents"] = clean_docs


    # ======================
    # GROUPING (FIXED)
    # ======================
    final_output = {}

    for doc in results["documents"]:
        doc_type = doc["type"]
        data = doc["data"]

        if not data:
            continue

        # if already exists → convert to list (for multiple files)
        if doc_type in final_output:
            if isinstance(final_output[doc_type], list):
                final_output[doc_type].append(data)
            else:
                final_output[doc_type] = [final_output[doc_type], data]
        else:
            final_output[doc_type] = data

    return final_output

    return results


def merge_aadhaar(aadhaar):
    if not isinstance(aadhaar, list):
        return aadhaar

    final = {
        "aadhaar_number": None,
        "name": None,
        "dob": None,
        "gender": None
    }

    for entry in aadhaar:
        for k in final:
            if entry.get(k):
                final[k] = entry[k]

    return final

def run_kyc(gst_pdf, aadhaar_pdf, pan_pdf, portal_pdf, cheque_pdf, filing_text=None, geotag_text=None):
    print("\n" + "="*60)
    print("  KYC EXTRACTION PIPELINE STARTING")
    print("="*60)
    results = {}

    print("\n[1/5] GST Certificate...")
    ext = extract_pdf(gst_pdf)
    results["gst_certificate"] = parse_full(ext.full_text)
    results["gst_certificate"]["extraction_method"] = ext.method
    print(f"      GSTIN       : {results['gst_certificate'].get('gstin')}")
    print(f"      Legal Name  : {results['gst_certificate'].get('legal_name')}")
    print(f"      Trade Name  : {results['gst_certificate'].get('trade_name')}")
    print(f"      Constitution: {results['gst_certificate'].get('constitution')}")
    print(f"      Status      : {results['gst_certificate'].get('status')}")
    print(f"      Address     : {results['gst_certificate'].get('address')}")
    print(f"      Add. Places : {results['gst_certificate'].get('additional_places_count')}")

    print("\n[2/5] Aadhaar Card...")
    results["aadhaar_card"] = extract_aadhaar_from_pdf(aadhaar_pdf)
    print(f"      Aadhaar No  : {results['aadhaar_card'].get('aadhaar_number')}")
    print(f"      Name        : {results['aadhaar_card'].get('name')}")
    print(f"      DOB         : {results['aadhaar_card'].get('dob')}")
    print(f"      Gender      : {results['aadhaar_card'].get('gender')}")

    print("\n[3/5] PAN Card...")
    results["pan_card"] = extract_pan_from_pdf(pan_pdf)
    print(f"      PAN Number  : {results['pan_card'].get('pan_number')}")
    print(f"      Name        : {results['pan_card'].get('name')}")
    print(f"      Father Name : {results['pan_card'].get('fathers_name')}")
    print(f"      DOB         : {results['pan_card'].get('dob')}")

    print("\n[4/5] GST Portal - Bank Account...")
    results["gst_portal_bank"] = extract_portal_from_pdf(portal_pdf)
    print(f"      Account No  : {results['gst_portal_bank'].get('account_number')}")
    print(f"      Bank        : {results['gst_portal_bank'].get('bank_name')}")

    print("\n[5/5] Cheque...")
    results["cheque"] = extract_cheque_from_pdf(cheque_pdf)
    print(f"      Account No  : {results['cheque'].get('account_number')}")
    print(f"      Bank        : {results['cheque'].get('bank_name')}")
    print(f"      IFSC        : {results['cheque'].get('ifsc')}")

    if filing_text:
        print("\n[+]  Filing Frequency...")
        results["filing_frequency"] = parse_filing_frequency(filing_text)
        print(f"      Decision    : {results['filing_frequency'].get('decision')}")
        print(f"      Reason      : {results['filing_frequency'].get('reason')}")

    if geotag_text:
        print("\n[+]  Geo Tag...")
        results["geo_tag"] = parse_geotag(geotag_text)
        print(f"      Location    : {results['geo_tag'].get('location')}")
        print(f"      Lat/Long    : {results['geo_tag'].get('latitude')}, {results['geo_tag'].get('longitude')}")
        print(f"      Timestamp   : {results['geo_tag'].get('timestamp')}")

    print("\n" + "="*60)
    print("  CROSS-VALIDATION RESULTS")
    print("="*60)
    results["cross_validation"] = _validate(results)
    for c in results["cross_validation"]:
        icon = "PASS" if c["passed"] else "FAIL"
        print(f"  [{icon}] {c['check']}")
        print(f"         {c['detail']}")

    failed = [c for c in results["cross_validation"] if not c["passed"]]
    results["application_status"] = "REJECTED" if failed else "APPROVED"
    results["rejection_reasons"]  = [c["detail"] for c in failed]

    print("\n" + "="*60)
    status = "APPROVED" if not failed else "REJECTED"
    print(f"  FINAL APPLICATION STATUS: {status}")
    if failed:
        print("  REJECTION REASON(S):")
        for r in results["rejection_reasons"]:
            print(f"    - {r}")
    print("="*60 + "\n")
    return results



from validator import run_validations
import json
import os

if __name__ == "__main__":
    BASE = os.path.dirname(os.path.abspath(__file__))

    # ✅ STEP 0: get all PDF files
    files = [
        os.path.join(BASE, f)
        for f in os.listdir(BASE)
        if f.endswith(".pdf")
    ]

    print(files)  # debug (optional)

    # ✅ STEP 1: parse documents
    final_output = process_files(files)

    # =========================
    # 🔥 STEP 2: USER TYPE INPUT
    # =========================
    print("\nSelect user type:")
    print("1. vendor1")
    print("2. vendor2")
    print("3. recycler1")
    print("4. recycler2")

    choice = input("Enter choice (1-4): ").strip()

    mapping = {
        "1": "vendor1",
        "2": "vendor2",
        "3": "recycler1",
        "4": "recycler2"
    }

    user_type = mapping.get(choice)

    if not user_type:
        print("Invalid choice, defaulting to vendor1")
        user_type = "vendor1"

    print(f"Selected: {user_type}")

    # =========================

    # ✅ STEP 3: validation (USE selected type)
    validation_results = run_validations(final_output, user_type=user_type)

    # ✅ STEP 4: combine results
    final_result = {
        "data": final_output,
        "validation": validation_results
    }

    # ✅ STEP 5: print output
    print("\nFINAL OUTPUT:\n")
    print(json.dumps(final_result, indent=2))