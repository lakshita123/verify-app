import re


'''
def classify_document(file_path: str, text: str) -> str:
    text_upper = text.upper()
    name = file_path.lower()

    # -----------------------
    # 1. STRONG FILE NAME RULES (most reliable)
    # -----------------------
    if "UDYAM REGISTRATION" in text_upper:
        return "udyam"
    if "aadhaar" in name or "aaa" in name:
        return "aadhaar"

    if "pan" in name:
        return "pan"

    if "cheque" in name:
        return "cheque"

    if "account" in name:
        return "gst_account"

    if "certificate" in name:
        return "gst_certificate"

    if "portal" in name:
        return "gst_portal"

    if "gstr3b" in name:
        return "gstr3b"

    # -----------------------
    # 2. CONTENT BASED (AFTER filename)
    # -----------------------

    # Aadhaar
    if re.search(r"\b\d{4}\s\d{4}\s\d{4}\b", text):
        return "aadhaar"

    # PAN
    if re.search(r"\b[A-Z]{5}\d{4}[A-Z]\b", text):
        return "pan"

    # GST PORTAL (put BEFORE gstr3b)
    if "SEARCH TAXPAYER" in text_upper or "GSTIN/UIN" in text_upper:
        return "gst_portal"

    # GST CERTIFICATE
    if "GSTIN" in text_upper and "LEGAL NAME" in text_upper:
        return "gst_certificate"

    # GST ACCOUNT
    if "IFSC" in text_upper:
        return "gst_account"

    # GSTR3B (put LAST)
    if "GSTR-3B" in text_upper or "GSTR3B" in text_upper:
        return "gstr3b"

    return "unknown"
    
'''

def classify_document(file_path: str, text: str) -> str:
    text_upper = text.upper()
    name = file_path.lower()

    # -----------------------
    # 1. STRONG FILE NAME RULES (most reliable)
    # -----------------------
    if "UDYAM REGISTRATION" in text_upper:
        return "udyam"

    if "aadhaar" in name or "aaa" in name:
        return "aadhaar"

    if "pan" in name:
        return "pan"

    if "cheque" in name:
        return "cheque"

    if "account" in name:
        return "gst_account"

    if "certificate" in name:
        return "gst_certificate"
        
    if "registration" in name:
        return "gst_certificate"

    if "portal" in name:
        return "gst_portal"

    if "gstr3b" in name:
        return "gstr3b"

    # -----------------------
    # 2. CONTENT BASED (AFTER filename)
    # -----------------------

    # Aadhaar
    if re.search(r"\b\d{4}\s\d{4}\s\d{4}\b", text):
        return "aadhaar"

    # PAN
    if re.search(r"\b[A-Z]{5}\d{4}[A-Z]\b", text):
        return "pan"

    # GST PORTAL
    if "SEARCH TAXPAYER" in text_upper or "GSTIN/UIN" in text_upper:
        return "gst_portal"

    # GST CERTIFICATE
    if "GSTIN" in text_upper and "LEGAL NAME" in text_upper:
        return "gst_certificate"

    # GSTR3B (⬅️ moved BEFORE IFSC)
    if "GSTR-3B" in text_upper or "GSTR3B" in text_upper:
        return "gstr3b"

    # GST ACCOUNT (⬅️ moved LAST so it doesn't override cheque)
    if "IFSC" in text_upper:
        return "gst_account"

    return "unknown"   
    
   
def classify_by_filename(file_path: str) -> str:
    name = file_path.lower()

    if "gst registration" in name:
        return "gst"

    if "aadhaar" in name or "aadhar" in name:
        return "aadhaar"

    if "pan" in name:
        return "pan"

    if "cheque" in name or "check" in name:
        return "cheque"

    if "bank" in name or "portal" in name or "gst bank" in name:
        return "bank"

    return "unknown"