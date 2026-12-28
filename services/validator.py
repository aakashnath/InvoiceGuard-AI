import math


def to_number(value):
    if value is None or value == "":
        return None

    try:
        number = float(str(value).replace(",", "").replace("₹", "").strip())
        if not math.isfinite(number):
            return None
        return number
    except (TypeError, ValueError):
        return None


def validate_invoice(data):
    data = dict(data)
    errors = []

    # Multiple invoice warning
    if data.get("multiple_invoices"):
        errors.append(
            "Multiple invoices detected in this file. "
            "Please review each extracted invoice separately."
        )

    # Required fields
    if not str(data.get("vendor") or "").strip():
        errors.append("Vendor name could not be identified.")

    if not str(data.get("invoice_number") or "").strip():
        errors.append("Invoice number could not be identified.")

    if not str(data.get("invoice_date") or "").strip():
        errors.append("Invoice date could not be identified.")

    # Normalize financial values
    subtotal = to_number(data.get("subtotal"))
    tax = to_number(data.get("tax"))
    total = to_number(data.get("total"))

    data["subtotal"] = subtotal
    data["tax"] = tax
    data["total"] = total

    if total is None:
        errors.append("Invoice total could not be identified.")
    elif total <= 0:
        errors.append("Invoice total must be greater than zero.")

    if subtotal is not None and subtotal < 0:
        errors.append("Subtotal cannot be negative.")

    if tax is not None and tax < 0:
        errors.append("Tax cannot be negative.")

    # Financial consistency
    if (
        subtotal is not None
        and tax is not None
        and total is not None
        and abs((subtotal + tax) - total) > 0.02
    ):
        errors.append("Subtotal plus tax does not match total.")

    data["validation_errors"] = errors

    if errors:
        data["status"] = "REVIEW REQUIRED"
    else:
        data["status"] = "READY FOR HUMAN REVIEW"

    return data