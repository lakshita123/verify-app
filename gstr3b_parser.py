import re
from utils import normalise

import re
from utils import normalise


def extract_tax_paid_in_cash(text: str):
    import re

    section = re.search(r"6\.1 Payment of tax(.+?)Breakup of tax liability", text, re.S)

    if not section:
        return {
            "tax_paid_in_cash_total": 0.0,
            "tax_paid_in_cash_gt_zero": False
        }

    block = section.group(1)

    # extract all numbers
    numbers = re.findall(r"\d+\.\d{2}", block)
    values = [float(n) for n in numbers]

    # 🔥 KEY FIX: only realistic cash values
    # (cash payments are usually small vs tax payable)
    cash_values = [v for v in values if 0 < v < 5000]

    total = sum(cash_values)

    return {
        "tax_paid_in_cash_total": round(total, 2),
        "tax_paid_in_cash_gt_zero": total > 0
    }
    

def parse_gstr3b(text: str) -> dict:
    text = normalise(text)

    gstin = re.search(r"GSTIN of the supplier\s+(\w+)", text)
    name = re.search(r"Legal name.*?\s([A-Z\s]+)", text)

    # 🚨 IMPORTANT: skip invalid parse
    if not gstin:
        return None

    data = {
        "type": "GSTR3B",
        "gstin": gstin.group(1),
        "legal_name": name.group(1).strip() if name else None,
    }

    data.update(extract_tax_paid_in_cash(text))

    return data
    

def extract_tax_paid_in_cash(text: str):
    # find section 6.1
    section = re.search(r"6\.1 Payment of tax(.+?)Breakup of tax liability", text, re.S)

    if not section:
        return {
            "tax_paid_in_cash_total": 0.0,
            "tax_paid_in_cash_gt_zero": False
        }

    block = section.group(1)

    # find all numbers in "Tax paid in cash" column
    # simple approach: pick all floats in this section
    numbers = re.findall(r"\b\d+\.\d{2}\b", block)

    values = [float(n) for n in numbers]

    # heuristic: cash values are usually towards end → filter small ones
    cash_values = [v for v in values if v > 0]

    total = sum(cash_values)

    return {
        "tax_paid_in_cash_total": round(total, 2),
        "tax_paid_in_cash_gt_zero": total > 0
    }