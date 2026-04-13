from config import CONFIG
from datetime import datetime
import re
from difflib import SequenceMatcher


def make_result(status, reason_pass, reason_fail):
    return {
        "status": status,
        "reason": reason_pass if status else reason_fail
    }

def get_doc(data, key):
    val = data.get(key, {})
    if isinstance(val, list):
        return val[0] if val else {}
    return val

def match_hsn(portal_hsn, config_hsn):
    if not portal_hsn or not config_hsn:
        return False

    # match if ANY config HSN is present in portal HSN
    for h in config_hsn:
        if h in portal_hsn:
            return True

    return False

# =========================
# HELPER FUNCTIONS
# =========================

'''def match_names(a, b):
    if not a or not b:
        return False
    return a.strip().lower() == b.strip().lower()'''



def clean_name(name):
    if not name:
        return None

    name = name.upper()
    name = name.replace("\n", " ")

    # remove non letters
    name = re.sub(r"[^A-Z ]", "", name)

    # remove extra spaces
    name = re.sub(r"\s+", " ", name)

    return name.strip()


def match_names(a, b):
    a = clean_name(a)
    b = clean_name(b)

    if not a or not b:
        return False

    similarity = SequenceMatcher(None, a, b).ratio()

    return similarity > 0.85
    
'''   
def run_validations(data: dict, user_type: str):
    results = {}




    # =========================
    # UDYAM VALIDATIONS
    # =========================

    udyam = data.get("udyam", {})

    if isinstance(udyam, list):
        udyam = udyam[0] if udyam else {}
    gst = data.get("gst_certificate", {})

    # handle list case
    if isinstance(gst, list):
        gst = gst[0] if gst else {}
    
    cheque = data.get("cheque", {})

    if isinstance(cheque, list):
        cheque = cheque[0] if cheque else {}
    # 1. NAME MATCH (Udyam vs GST trade name)
    results["udyam_name_match"] = match_names(
        udyam.get("enterprise_name"),
        gst.get("trade_name")
    )

    # 2. ADDRESS MATCH (PIN + CITY)
    pincode = udyam.get("pincode")
    city = udyam.get("city")
    gst_address = str(gst.get("address", "")).lower()

    results["udyam_address_match"] = False

    if pincode and city:
        results["udyam_address_match"] = (
            pincode in gst_address
            and city.lower() in gst_address
        )

    # 3. BANK MATCH
    results["udyam_bank_match"] = (
        udyam.get("account_number") == cheque.get("account_number")
    )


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

    if isinstance(portal, list):
        portal = portal[0] if portal else {}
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
'''


def run_validations(data: dict, user_type: str):
    results = {}

    # =========================
    # NORMALIZE ALL DOCS (IMPORTANT)
    # =========================
    aadhaar = get_doc(data, "aadhaar")
    gst = get_doc(data, "gst_certificate")
    cheque = get_doc(data, "cheque")
    gst_account = get_doc(data, "gst_account")
    portal = get_doc(data, "gst_portal")
    udyam = get_doc(data, "udyam")

    # =========================
    # UDYAM VALIDATIONS
    # =========================
    '''results["udyam_name_match"] = match_names(
        udyam.get("enterprise_name"),
        gst.get("trade_name")
    )'''
    status = match_names(
    udyam.get("enterprise_name"),
    gst.get("trade_name")
    )

    results["udyam_name_match"] = make_result(
        status,
        "Udyam name matches GST trade name",
        f"Mismatch: Udyam='{udyam.get('enterprise_name')}' vs GST='{gst.get('trade_name')}'"
    )

    # ADDRESS MATCH
    pincode = udyam.get("pincode")
    city = udyam.get("city")
    gst_address = str(gst.get("address", "")).lower()

    results["udyam_address_match"] = False

    status = False
    if pincode and city:
        status = (pincode in gst_address and city.lower() in gst_address)

    results["udyam_address_match"] = make_result(
        status,
        "Udyam address matches GST address",
        f"Mismatch: Pincode/City not found in GST address"
    ) 
    '''if pincode and city:
        results["udyam_address_match"] = (
            pincode in gst_address and city.lower() in gst_address
        )'''
       
    # BANK MATCH
    '''results["udyam_bank_match"] = (
        udyam.get("account_number") == cheque.get("account_number")
    )'''
    status = (
    udyam.get("account_number") ==
    cheque.get("account_number")
    )

    results["udyam_bank_match"] = make_result(
        status,
        "Udyam and Cheque account match",
        f"Mismatch: Udyam='{udyam.get('account_number')}' vs Cheque='{cheque.get('account_number')}'"
    )

    # =========================
    # CORE VALIDATIONS
    # =========================

    # Aadhaar vs GST legal name
    '''results["name_match"] = match_names(
        aadhaar.get("name"),
        gst.get("legal_name")
    )'''
    
    status = match_names(
    aadhaar.get("name"),
    gst.get("legal_name")
    )

    results["name_match"] = make_result(
        status,
        "Aadhaar name matches GST legal name",
        f"Mismatch: Aadhaar='{aadhaar.get('name')}' vs GST='{gst.get('legal_name')}'"
    )

    # GST Account vs Cheque
    '''results["bank_match"] = (
        gst_account.get("account_number")
        == cheque.get("account_number")
    )'''
    status = (
    gst_account.get("account_number") ==
    cheque.get("account_number")
    )

    results["bank_match"] = make_result(
        status,
        "Bank account matches between GST and Cheque",
        f"Mismatch: GST='{gst_account.get('account_number')}' vs Cheque='{cheque.get('account_number')}'"
    )

    # Constitution
    #results["constitution"] = gst.get("constitution")

    constitution = gst.get("constitution")

    results["constitution"] = {
        "status": constitution is not None,
        "reason": f"Constitution: {constitution}" if constitution else "Constitution missing"
    }

    # =========================
    # GST PORTAL FLAGS
    # =========================
    #results["aadhaar_authenticated"] = portal.get("aadhaar_authenticated")
    
    status = portal.get("aadhaar_authenticated")

    results["aadhaar_authenticated"] = {
        "status": status,
        "reason": "Aadhaar is authenticated" if status else "Aadhaar not authenticated"
    }
    
    #results["ekyc_verified"] = portal.get("ekyc_verified")
    status = portal.get("ekyc_verified")

    results["ekyc_verified"] = {
        "status": status,
        "reason": "eKYC is verified" if status else "eKYC not verified"
    }
    
    
    #results["taxpayer_type"] = portal.get("taxpayer_type")

    taxpayer = portal.get("taxpayer_type")

    results["taxpayer_type"] = {
        "status": taxpayer is not None,
        "reason": f"Taxpayer type: {taxpayer}" if taxpayer else "Taxpayer type missing"
    }

    # =========================
    # HSN MATCH
    # =========================
    '''results["hsn_match"] = match_hsn(
        portal.get("hsn_codes", []),
        CONFIG.get(user_type, [])
    )'''
    status = match_hsn(
    portal.get("hsn_codes", []),
    CONFIG.get(user_type, [])
    )

    results["hsn_match"] = make_result(
        status,
        "HSN matches config",
        f"Mismatch: Portal HSN={portal.get('hsn_codes')} vs Config={CONFIG.get(user_type)}"
    )

    # =========================
    # FILING VALIDATION
    # =========================
    '''results["gstr3b_filing"] = validate_3b_dates(
        portal.get("gstr3b_dates", [])
    )'''
    res = validate_3b_dates(portal.get("gstr3b_dates", []))

    results["gstr3b_filing"] = {
        "status": res["valid"],
        "invalid_dates": res["invalid_dates"],
        "reason":  res["reason"]
    }

    '''results["gstr1_ff_filing"] = validate_1ff_dates(
        portal.get("gstr1_ff_dates", [])
    )'''
    res = validate_1ff_dates(portal.get("gstr1_ff_dates", []))

    results["gstr1_ff_filing"] = {
        "status": res["valid"],
        "invalid_dates": res["invalid_dates"],
        "reason":  res["reason"]
    }

    return results
    
def validate_3b_dates(dates):
    if not dates:
        return {
            "valid": False,
            "invalid_dates": [],
            "reason": "No GSTR3B data found"
        }

    invalid = []

    for d in dates:
        try:
            if int(d[:2]) > 21:
                invalid.append(d)
        except:
            invalid.append(d)

    return {
        "valid": len(invalid) == 0,
        "invalid_dates": invalid,
        "reason": "All dates within 21st" if not invalid
                  else f"Late filings: {invalid}"
    }


def validate_1ff_dates(dates):
    if not dates:
        return {
            "valid": False,
            "invalid_dates": [],
            "reason": "No GSTR1/IFF data found"
        }

    invalid = []

    for d in dates:
        try:
            if int(d[:2]) > 11:
                invalid.append(d)
        except:
            invalid.append(d)

    return {
        "valid": len(invalid) == 0,
        "invalid_dates": invalid,
        "reason": "All dates within 11th" if not invalid
                  else f"Late filings: {invalid}"
    }