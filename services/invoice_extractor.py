import re
from io import BytesIO

import pymupdf
import pytesseract
from PIL import Image

from config import TESSERACT_PATH


pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


# ==================================================
# 1. PAGE-WISE TEXT EXTRACTION
# ==================================================

def extract_page_texts(file_path):

    extension = file_path.rsplit(".", 1)[-1].lower()
    pages = []

    if extension == "pdf":

        with pymupdf.open(file_path) as document:

            for page_number, page in enumerate(document, start=1):

                page_text = page.get_text(
                    "text",
                    sort=True
                ).strip()

                page_blocks = page.get_text("blocks")

                if len(page_text) < 30:

                    pix = page.get_pixmap(
                        matrix=pymupdf.Matrix(2, 2),
                        alpha=False
                    )

                    image_bytes = pix.tobytes("png")

                    with Image.open(BytesIO(image_bytes)) as image:

                        page_text = pytesseract.image_to_string(
                            image,
                            config="--psm 6"
                        ).strip()

                if page_text:

                    pages.append({
                        "page_number": page_number,
                        "text": page_text,
                        "blocks": page_blocks
                    })

    elif extension in ("png", "jpg", "jpeg"):

        with Image.open(file_path) as image:

            page_text = pytesseract.image_to_string(
                image,
                config="--psm 6"
            ).strip()

        if page_text:

            pages.append({
                "page_number": 1,
                "text": page_text,
                "blocks": []
            })

    else:

        raise ValueError("Unsupported invoice file format.")

    if not pages:
        raise ValueError("No readable text found in the invoice.")

    return pages


def extract_text(file_path):

    pages = extract_page_texts(file_path)

    return "\n\n".join(
        page["text"] for page in pages
    )


# ==================================================
# 2. HELPER FUNCTIONS
# ==================================================

def clean_value(value):

    if not value:
        return None

    value = re.sub(
        r"\s+",
        " ",
        str(value)
    ).strip(" \t\r\n:,-")

    return value if value else None


def parse_amount(value):

    if value is None:
        return None

    try:

        return round(
            float(str(value).replace(",", "").strip()),
            2
        )

    except (ValueError, AttributeError):

        return None


def decimal_values(text):

    matches = re.findall(
        r"(?<![A-Za-z0-9])"
        r"-?\d[\d,]*\.\d{1,2}",
        text
    )

    values = []

    for item in matches:

        value = parse_amount(item)

        if value is not None:
            values.append(value)

    return values


# ==================================================
# 3. VENDOR EXTRACTION
# ==================================================

def extract_vendor(text):

    match = re.search(
        r"(?im)^\s*Billed\s+From\s*$"
        r"\s*\n\s*([^\n]+)",
        text
    )

    if match:

        vendor = clean_value(match.group(1))

        if vendor:
            return vendor

    lines = text.splitlines()

    column_labels = re.compile(
        r"\b(?:Sold\s+By|Billing\s+Address|"
        r"Shipping\s+Address)\b",
        re.IGNORECASE
    )

    for index, line in enumerate(lines):

        if not re.search(
            r"\bSold\s+By\b",
            line,
            re.IGNORECASE
        ):
            continue

        candidate = clean_value(
            column_labels.sub("", line)
        )

        if candidate:

            candidate = candidate.split(",")[0].strip()

            if candidate:
                return candidate

        for next_line in lines[index + 1:index + 6]:

            candidate = clean_value(
                column_labels.sub("", next_line)
            )

            if not candidate:
                continue

            if re.match(
                r"^(GST|GSTIN|PAN|Invoice|Order)\b",
                candidate,
                re.IGNORECASE
            ):
                continue

            candidate = candidate.split(",")[0].strip()

            if candidate:
                return candidate

    return None


# ==================================================
# 4. FLIPKART AMOUNT EXTRACTION
# ==================================================

def extract_flipkart_amounts(text):

    start = re.search(
        r"Delivery\s+Charges",
        text,
        re.IGNORECASE
    )

    if not start:
        return None, None, None

    section = text[start.end():start.end() + 350]

    amounts = re.findall(
        r"(?:Rs\.?\s*|₹\s*)?([\d,]+\.\d{2})",
        section,
        re.IGNORECASE
    )

    if len(amounts) < 5:
        return None, None, None

    values = [
        parse_amount(value)
        for value in amounts[:5]
    ]

    if any(value is None for value in values):
        return None, None, None

    gross, subtotal, sgst, cgst, total = values

    tax = round(sgst + cgst, 2)

    return subtotal, tax, total


# ==================================================
# 5. MARKETPLACE AMOUNT EXTRACTION
# ==================================================

def extract_marketplace_amounts(text):

    row_pattern = (
        r"(?<![\d.])"
        r"(\d{1,3})\s+"
        r"([\d,]+\.\d{2})\s+"
        r"(-?[\d,]+\.\d{2})\s+"
        r"([\d,]+\.\d{2})\s+"
        r"([\d,]+\.\d{2})\s+"
        r"([\d,]+\.\d{2})\s+"
        r"([\d,]+\.\d{2})"
    )

    match = re.search(
        row_pattern,
        text,
        re.DOTALL
    )

    if not match:
        return None, None, None

    subtotal = parse_amount(match.group(4))
    igst = parse_amount(match.group(5))
    cess = parse_amount(match.group(6))
    total = parse_amount(match.group(7))

    if None in (subtotal, igst, cess, total):
        return None, None, None

    calculated_total = round(
        subtotal + igst + cess,
        2
    )

    if abs(calculated_total - total) > 0.02:
        return None, None, None

    tax = round(igst + cess, 2)

    return subtotal, tax, total


# ==================================================
# 6. SUMMARY AMOUNT EXTRACTION
# ==================================================

def extract_summary_amounts(text):

    pattern = (
        r"(?im)^[ \t]*Total[ \t]+"
        r"(?:Rs\.?[ \t]*|₹[ \t]*)?"
        r"([\d,]+\.\d{2})[ \t]+"
        r"(?:Rs\.?[ \t]*|₹[ \t]*)?"
        r"([\d,]+\.\d{2})[ \t]*$"
    )

    matches = list(re.finditer(pattern, text))

    if not matches:
        return None, None, None

    match = matches[-1]

    tax = parse_amount(match.group(1))
    total = parse_amount(match.group(2))

    if tax is None or total is None or tax > total:
        return None, None, None

    subtotal = round(total - tax, 2)

    if abs(subtotal + tax - total) > 0.02:
        return None, None, None

    return subtotal, tax, total


# ==================================================
# 7. GENERIC TOTAL EXTRACTION
# ==================================================

def extract_generic_total(text):

    patterns = [

        r"\bTOTAL\s+PRICE\s*:\s*"
        r"(?:Rs\.?|₹)?\s*([\d,]+\.\d{2})",

        r"\bGrand\s+Total\s*[:\-]?\s*"
        r"(?:Rs\.?|₹)?\s*([\d,]+\.\d{2})",

        r"\bInvoice\s+Total\s*[:\-]?\s*"
        r"(?:Rs\.?|₹)?\s*([\d,]+\.\d{2})",

    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:
            return parse_amount(match.group(1))

    return None


# ==================================================
# 8. INVOICE NUMBER EXTRACTION
# ==================================================

def extract_invoice_number(text):

    pair_match = re.search(
        r"(?im)^[ \t]*Order\s+Number[ \t]+"
        r"Invoice\s+Number[ \t]*\r?\n"
        r"[ \t]*([A-Z0-9][A-Z0-9/-]*)[ \t]+"
        r"([A-Z0-9][A-Z0-9/-]*)",
        text
    )

    if pair_match:
        return pair_match.group(2).strip(), False

    invoice_pattern = (
        r"\b(?:Tax\s+Invoice\s+Number|"
        r"Invoice\s+(?:Number|No\.?))"
        r"\s*[:#-]?\s*"
        r"([A-Z0-9][A-Z0-9/-]{4,})"
    )

    matches = re.findall(
        invoice_pattern,
        text,
        re.IGNORECASE
    )

    matches = list(dict.fromkeys(
        value.strip() for value in matches
    ))

    invoice_number = matches[0] if matches else None

    return invoice_number, len(matches) > 1


# ==================================================
# 9. DATE EXTRACTION
# ==================================================

def extract_invoice_date(text):

    pair_match = re.search(
        r"(?im)^[ \t]*Order\s+Date[ \t]+"
        r"Invoice\s+Date[ \t]*\r?\n"
        r"[ \t]*\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"
        r"[ \t]+"
        r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
        text
    )

    if pair_match:
        return pair_match.group(1).strip()

    patterns = [

        r"\bInvoice\s+Date\b\s*[:#-]?\s*[^\d]{0,40}"
        r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",

        r"\bDate\s+of\s+Invoice\b\s*[:#-]?\s*[^\d]{0,40}"
        r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})"

    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:
            return match.group(1).strip()

    return None


def extract_due_date(text):

    patterns = [

        r"\b(?:Payment\s+)?Due\s+Date\b\s*[:#-]?\s*[^\d]{0,40}"
        r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",

        r"\bPayable\s+By\b\s*[:#-]?\s*[^\d]{0,40}"
        r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",

        r"\bPay\s+By\b\s*[:#-]?\s*[^\d]{0,40}"
        r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})"

    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:
            return match.group(1).strip()

    return None


# ==================================================
# 9A. CUSTOMER INFORMATION EXTRACTION
# ==================================================

def extract_bill_to_details(text):

    match = re.search(
        r"\bBILL\s*TO\s*:?\s*(.*?)"
        r"(?=\bSHIP\s*TO\b|\bPlace\s+of\s+Supply\b|$)",
        text,
        re.IGNORECASE | re.DOTALL
    )

    if not match:
        return None, None

    section = match.group(1)

    section = re.sub(
        r"\b(?:Tax\s+Invoice|Original\s+For\s+Recipient)\b",
        " ",
        section,
        flags=re.IGNORECASE
    )

    section = re.sub(
        r"\s+",
        " ",
        section
    ).strip()

    if not section:
        return None, None

    address_pattern = (
        r"\b(?:"
        r"[A-Z]{1,5}[-/]\d+"
        r"|Flat\b|House\b|Plot\b|Building\b"
        r"|Road\b|Street\b|Lane\b|Block\b"
        r"|Apartment\b|Apt\.?\b"
        r")"
    )

    address_match = re.search(
        address_pattern,
        section,
        re.IGNORECASE
    )

    if address_match:

        name = section[:address_match.start()].strip(" ,:-")

        address = section[address_match.start():].strip(" ,:-")

    else:

        parts = section.split(",", 1)

        name = parts[0].strip()

        address = (
            parts[1].strip()
            if len(parts) > 1
            else None
        )

    return clean_value(name), clean_value(address)


def extract_bill_to_details_from_blocks(page_blocks):

    blocks = []

    for block in page_blocks or []:

        if len(block) < 5:
            continue

        x0, y0, x1, y1, block_text = block[:5]

        block_text = clean_value(block_text)

        if block_text:

            blocks.append({
                "x0": x0,
                "y0": y0,
                "x1": x1,
                "y1": y1,
                "text": block_text
            })

    billing_header = None
    shipping_header = None

    for block in blocks:

        if re.search(
            r"^\s*Billing\s+Address\s*$",
            block["text"],
            re.IGNORECASE
        ):
            billing_header = block

        elif re.search(
            r"^\s*Shipping\s+Address\s*$",
            block["text"],
            re.IGNORECASE
        ):
            shipping_header = block

    if not billing_header:
        return None, None

    shipping_x = (
        shipping_header["x0"]
        if shipping_header
        else float("inf")
    )

    candidates = []

    for block in blocks:

        if block is billing_header:
            continue

        if block["y0"] < billing_header["y1"] - 2:
            continue

        if block["x0"] < billing_header["x0"] - 15:
            continue

        if block["x0"] >= shipping_x - 10:
            continue

        candidates.append(block)

    if not candidates:
        return None, None

    content_block = min(
        candidates,
        key=lambda item: item["y0"]
    )

    content = content_block["text"]

    content = re.sub(
        r"\s+",
        " ",
        content
    ).strip()

    if not content:
        return None, None

    # The first line is normally the customer's name.
    parts = [
        clean_value(part)
        for part in content.splitlines()
        if clean_value(part)
    ]

    if len(parts) > 1:

        name = parts[0]
        address = clean_value(" ".join(parts[1:]))

    else:

        # PyMuPDF may return the entire block as one line.
        # Use the first comma as a fallback separator.
        comma_parts = content.split(",", 1)

        name = comma_parts[0].strip()

        address = (
            comma_parts[1].strip()
            if len(comma_parts) > 1
            else None
        )

    return clean_value(name), clean_value(address)


# ==================================================
# 9B. MARKETPLACE PRODUCT DESCRIPTION
# ==================================================

def extract_marketplace_product_description_from_blocks(page_blocks):

    blocks = []

    for block in page_blocks or []:

        if len(block) < 5:
            continue

        x0, y0, x1, y1, block_text = block[:5]

        block_text = clean_value(block_text)

        if block_text:

            blocks.append({
                "x0": x0,
                "y0": y0,
                "x1": x1,
                "y1": y1,
                "text": block_text
            })

    hsn_block = None

    for block in blocks:

        if re.search(
            r"\bHSN\s*:",
            block["text"],
            re.IGNORECASE
        ):
            hsn_block = block
            break

    if not hsn_block:
        return None

    candidates = []

    for block in blocks:

        if block is hsn_block:
            continue

        if block["x1"] > hsn_block["x0"] + 10:
            continue

        if block["y1"] < hsn_block["y0"] - 25:
            continue

        if block["y0"] > hsn_block["y1"] + 30:
            continue

        if re.search(
            r"^(Product|Description|Qty|Quantity|Amount)\b",
            block["text"],
            re.IGNORECASE
        ):
            continue

        candidates.append(block)

    if not candidates:
        return None

    product_block = min(
        candidates,
        key=lambda item: abs(
            item["y0"] - hsn_block["y0"]
        )
    )

    description = product_block["text"]

    # Remove SKU and serial-number suffix.
    description = re.split(
        r"\s*\|\s*(?:[A-Z0-9-]{3,}|IMEI|Sr\.?\s*No)",
        description,
        maxsplit=1,
        flags=re.IGNORECASE
    )[0]

    description = re.sub(
        r"\bIMEI\s*/?\s*Sr\.?\s*No\s*:?.*$",
        "",
        description,
        flags=re.IGNORECASE
    )

    return clean_value(description)


# ==================================================
# 10. FLIPKART LINE ITEM EXTRACTION
# ==================================================

def extract_flipkart_line_items(text):

    line_items = []

    match = re.search(
        r"Delivery\s+Charges\s+"
        r"996819\s+"
        r"([\d.]+)\s+"
        r"(?:₹|Rs\.?)?\s*([\d,]+\.\d{2})\s+"
        r"(?:₹|Rs\.?)?\s*([\d,]+\.\d{2})\s+"
        r"(?:₹|Rs\.?)?\s*([\d,]+\.\d{2})\s+"
        r"(?:₹|Rs\.?)?\s*([\d,]+\.\d{2})\s+"
        r"(?:₹|Rs\.?)?\s*([\d,]+\.\d{2})",
        text,
        re.IGNORECASE | re.DOTALL
    )

    if not match:
        return line_items

    line_items.append({

        "description": "Delivery Charges",
        "hsn": "996819",
        "quantity": parse_amount(match.group(1)),
        "gross_amount": parse_amount(match.group(2)),
        "taxable_value": parse_amount(match.group(3)),
        "sgst": parse_amount(match.group(4)),
        "cgst": parse_amount(match.group(5)),
        "total": parse_amount(match.group(6))

    })

    return line_items


# ==================================================
# 11. MARKETPLACE LINE ITEM EXTRACTION
# ==================================================

def extract_marketplace_line_items(text, page_blocks=None):

    line_items = []
    lines = text.splitlines()

    hsn_index = None
    hsn = None

    for index, line in enumerate(lines):

        match = re.search(
            r"\bHSN\s*:\s*(\d{4,8})",
            line,
            re.IGNORECASE
        )

        if match:

            hsn_index = index
            hsn = match.group(1)

            break

    if hsn_index is None:
        return line_items

    description_parts = []

    for line in lines[max(0, hsn_index - 8):hsn_index]:

        line = clean_value(line)

        if not line:
            continue

        if re.search(
            r"Product|Description|Gross|Taxable|"
            r"Discount|Total|Amount|Qty|IGST|CESS",
            line,
            re.IGNORECASE
        ):
            continue

        description_parts.append(line)

    number_pattern = re.compile(
        r"(?<![\d.])"
        r"(\d+(?:\.\d+)?)\s+"
        r"([\d,]+\.\d{2})\s+"
        r"(-?[\d,]+\.\d{2})\s+"
        r"([\d,]+\.\d{2})\s+"
        r"([\d,]+\.\d{2})\s+"
        r"([\d,]+\.\d{2})\s+"
        r"([\d,]+\.\d{2})"
    )

    remaining_text = "\n".join(
        lines[hsn_index + 1:]
    )

    row_match = number_pattern.search(remaining_text)

    if not row_match:
        return line_items

    after_row = remaining_text[row_match.end():]

    for line in after_row.splitlines():

        line = clean_value(line)

        if not line:
            continue

        if re.search(
            r"IMEI|CESS\s*:|Shipping|TOTAL PRICE|"
            r"TOTAL QTY|Seller Registered|All values",
            line,
            re.IGNORECASE
        ):
            break

        if re.search(r"\d+\.\d{2}", line):
            break

        description_parts.append(line)

    # Prefer full description from PDF block coordinates.
    description = None

    if page_blocks:

        description = (
            extract_marketplace_product_description_from_blocks(
                page_blocks
            )
        )

    # Fallback to original text-based extraction.
    if not description:

        description = clean_value(
            " ".join(description_parts)
        )

    quantity = parse_amount(row_match.group(1))
    gross = parse_amount(row_match.group(2))
    discount = parse_amount(row_match.group(3))
    taxable = parse_amount(row_match.group(4))
    igst = parse_amount(row_match.group(5))
    cess = parse_amount(row_match.group(6))
    total = parse_amount(row_match.group(7))

    if total is None:
        return line_items

    line_items.append({

        "description": description,
        "hsn": hsn,
        "quantity": quantity,
        "gross_amount": gross,
        "discount": discount,
        "taxable_value": taxable,
        "igst": igst,
        "cess": cess,
        "total": total

    })

    # Extract shipping and handling row if present.
    shipping_index = None

    for index, line in enumerate(lines):

        if re.search(
            r"Shipping\s+and\s+Handling",
            line,
            re.IGNORECASE
        ):

            shipping_index = index
            break

    if shipping_index is not None:

        shipping_text = "\n".join(
            lines[shipping_index:shipping_index + 8]
        )

        shipping_pattern = re.compile(
            r"Shipping\s+and\s+Handling\s+"
            r"([\d.]+)\s+"
            r"([\d,]+\.\d{2})\s+"
            r"(-?[\d,]+(?:\.\d{2})?)\s+"
            r"([\d,]+\.\d{2})\s+"
            r"([\d,]+\.\d{2})\s+"
            r"([\d,]+\.\d{2})\s+"
            r"([\d,]+\.\d{2})",
            re.IGNORECASE | re.DOTALL
        )

        shipping_match = shipping_pattern.search(
            shipping_text
        )

        if shipping_match:

            shipping_quantity = parse_amount(
                shipping_match.group(1)
            )

            shipping_gross = parse_amount(
                shipping_match.group(2)
            )

            shipping_discount = parse_amount(
                shipping_match.group(3)
            )

            shipping_taxable = parse_amount(
                shipping_match.group(4)
            )

            shipping_igst = parse_amount(
                shipping_match.group(5)
            )

            shipping_cess = parse_amount(
                shipping_match.group(6)
            )

            shipping_total = parse_amount(
                shipping_match.group(7)
            )

            if shipping_total is not None:

                line_items.append({

                    "description": "Shipping and Handling",
                    "hsn": None,
                    "quantity": shipping_quantity,
                    "gross_amount": shipping_gross,
                    "discount": shipping_discount,
                    "taxable_value": shipping_taxable,
                    "igst": shipping_igst,
                    "cess": shipping_cess,
                    "total": shipping_total

                })

    return line_items


# ==================================================
# 12. LINE ITEM ROUTER
# ==================================================

def extract_line_items(text, page_blocks=None):

    if re.search(
        r"\bBilled\s+From\b",
        text,
        re.IGNORECASE
    ):

        return extract_flipkart_line_items(text)

    return extract_marketplace_line_items(
        text,
        page_blocks
    )


# ==================================================
# 13. EXTRACT ONE INVOICE
# ==================================================

def extract_invoice_data(text, page_blocks=None):

    invoice_number, multiple_invoices = (
        extract_invoice_number(text)
    )

    vendor = extract_vendor(text)

    invoice_date = extract_invoice_date(text)

    due_date = extract_due_date(text)

    bill_to_name = None
    bill_to_address = None

    if page_blocks:

        bill_to_name, bill_to_address = (
            extract_bill_to_details_from_blocks(
                page_blocks
            )
        )

    if not bill_to_name and not bill_to_address:

        bill_to_name, bill_to_address = (
            extract_bill_to_details(text)
        )

    subtotal, tax, total = extract_flipkart_amounts(text)

    if total is None:

        subtotal, tax, total = (
            extract_marketplace_amounts(text)
        )

    if total is None:

        subtotal, tax, total = (
            extract_summary_amounts(text)
        )

    if total is None:

        total = extract_generic_total(text)

    line_items = extract_line_items(
        text,
        page_blocks
    )

    return {

        "vendor": vendor,

        "invoice_number": invoice_number,

        "invoice_date": invoice_date,

        "due_date": due_date,

        "bill_to_name": bill_to_name,

        "bill_to_address": bill_to_address,

        "subtotal": subtotal,

        "tax": tax,

        "total": total,

        "line_items": line_items,

        "extracted_text": text,

        "multiple_invoices": multiple_invoices

    }


# ==================================================
# 14. PROCESS ALL INVOICES PAGE BY PAGE
# ==================================================

def process_invoice(file_path):

    pages = extract_page_texts(file_path)

    extracted_invoices = []

    for page in pages:

        invoice_data = extract_invoice_data(
            page["text"],
            page.get("blocks")
        )

        invoice_data["page_number"] = (
            page["page_number"]
        )

        extracted_invoices.append(invoice_data)

    return extracted_invoices
