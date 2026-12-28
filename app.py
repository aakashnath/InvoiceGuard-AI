import os
import json
import math
import uuid

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from werkzeug.utils import secure_filename

import config
from database import db
from services.invoice_extractor import process_invoice
from services.validator import validate_invoice


app = Flask(__name__)
app.secret_key = config.SECRET_KEY

app.config["UPLOAD_FOLDER"] = config.UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = config.MAX_FILE_SIZE

os.makedirs(config.UPLOAD_FOLDER, exist_ok=True)

db.init_db()


# --------------------------------------------------
# JSON HELPER
# --------------------------------------------------

def safe_json(value, default=None):

    if default is None:
        default = []

    if not value:
        return default

    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default


app.jinja_env.filters["from_json"] = safe_json


# --------------------------------------------------
# GENERAL HELPERS
# --------------------------------------------------

def allowed_file(filename):

    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in config.ALLOWED_EXTENSIONS
    )


def parse_amount(value):

    if value is None:
        return None

    value = str(value).strip()

    if not value:
        return None

    value = (
        value.replace(",", "")
        .replace("₹", "")
        .replace("Rs.", "")
        .replace("Rs", "")
        .strip()
    )

    try:
        number = float(value)

        if not math.isfinite(number):
            return None

        return number

    except (TypeError, ValueError):
        return None


def serialize_invoice(invoice):

    invoice = dict(invoice)

    invoice["line_items"] = safe_json(
        invoice.get("line_items"),
        []
    )

    invoice["validation_errors"] = safe_json(
        invoice.get("validation_errors"),
        []
    )

    return invoice


# --------------------------------------------------
# UPLOADED FILE CLEANUP
# --------------------------------------------------

def remove_uploaded_file(filename):

    if not filename:
        return False

    safe_name = os.path.basename(filename)

    if safe_name != filename:
        app.logger.warning(
            "Unsafe uploaded filename rejected: %s",
            filename
        )
        return False

    upload_folder = os.path.realpath(
        app.config["UPLOAD_FOLDER"]
    )

    file_path = os.path.realpath(
        os.path.join(upload_folder, safe_name)
    )

    # Prevent deleting files outside the upload directory.
    if os.path.commonpath(
        [upload_folder, file_path]
    ) != upload_folder:
        app.logger.warning(
            "File outside upload directory rejected: %s",
            filename
        )
        return False

    if os.path.isfile(file_path):

        try:
            os.remove(file_path)
            return True

        except OSError:
            app.logger.exception(
                "Could not remove uploaded file: %s",
                filename
            )

    return False


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.route("/")
def home():

    invoices = db.get_all_invoices()

    return render_template(
        "index.html",
        invoices=invoices
    )


# --------------------------------------------------
# UPLOAD
# --------------------------------------------------

@app.route("/upload", methods=["POST"])
def upload_invoice():

    if "invoice" not in request.files:
        flash("No file was selected.")
        return redirect(url_for("home"))

    file = request.files["invoice"]

    if not file or not file.filename:
        flash("Please select an invoice.")
        return redirect(url_for("home"))

    if not allowed_file(file.filename):
        flash("Only PDF, PNG, JPG and JPEG files are allowed.")
        return redirect(url_for("home"))

    original_name = secure_filename(file.filename)

    if not original_name:
        flash("Invalid filename.")
        return redirect(url_for("home"))

    extension = original_name.rsplit(".", 1)[1].lower()
    stored_name = f"{uuid.uuid4().hex}.{extension}"

    file_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        stored_name
    )

    saved_invoice_ids = []

    try:

        file.save(file_path)

        extracted_invoices = process_invoice(file_path)

        if not extracted_invoices:
            raise ValueError("No invoice data could be extracted.")

        for extracted in extracted_invoices:

            extracted = validate_invoice(extracted)

            duplicate = db.find_duplicate(
                extracted.get("vendor"),
                extracted.get("invoice_number")
            )

            if duplicate:

                extracted["status"] = "DUPLICATE - REVIEW REQUIRED"

                warning = (
                    f"Possible duplicate of invoice record #{duplicate['id']}."
                )

                if warning not in extracted["validation_errors"]:
                    extracted["validation_errors"].append(warning)

            extracted["filename"] = stored_name

            extracted["line_items"] = json.dumps(
                extracted.get("line_items", []),
                ensure_ascii=False
            )

            extracted["extracted_text"] = (
                extracted.get("extracted_text") or ""
            )

            extracted["validation_errors"] = json.dumps(
                extracted.get("validation_errors", []),
                ensure_ascii=False
            )

            invoice_id = db.save_invoice(extracted)
            saved_invoice_ids.append(invoice_id)

        flash(
            f"{len(saved_invoice_ids)} invoice(s) extracted and saved. "
            "Please review the extracted information."
        )

        return redirect(
            url_for(
                "review_invoice",
                invoice_id=saved_invoice_ids[0]
            )
        )

    except Exception:

        app.logger.exception("Invoice processing failed")

        if not saved_invoice_ids and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                app.logger.exception("Could not remove failed upload")

        flash(
            "Invoice processing failed. Please check the file "
            "and try again."
        )

        return redirect(url_for("home"))


# --------------------------------------------------
# DELETE SINGLE INVOICE
# --------------------------------------------------

@app.route("/delete/<int:invoice_id>", methods=["POST"])
def delete_invoice(invoice_id):

    try:

        # Database function returns the deleted invoice's filename.
        filename = db.delete_invoice(invoice_id)

        if filename is None:
            flash("Invoice record not found.")
            return redirect(url_for("home"))

        # A single uploaded document can contain multiple invoices.
        # Keep the file if another invoice record still uses it.
        if not db.filename_in_use(filename):
            remove_uploaded_file(filename)

        flash(
            f"Invoice record #{invoice_id} deleted successfully."
        )

    except Exception:

        app.logger.exception(
            "Could not delete invoice record #%s",
            invoice_id
        )

        flash("Could not delete the invoice. Please try again.")

    return redirect(url_for("home"))


# --------------------------------------------------
# CLEAR ALL INVOICE HISTORY
# --------------------------------------------------

@app.route("/clear-history", methods=["POST"])
def clear_invoice_history():

    try:

        # Returns unique filenames before deleting all records.
        filenames = db.clear_all_invoices()

        # Database records are now deleted.
        # Remove each associated uploaded file once.
        for filename in filenames:
            remove_uploaded_file(filename)

        if filenames:
            flash("All invoice history has been cleared.")
        else:
            flash("There is no invoice history to clear.")

    except Exception:

        app.logger.exception(
            "Could not clear invoice history"
        )

        flash(
            "Could not clear invoice history. Please try again."
        )

    return redirect(url_for("home"))


# --------------------------------------------------
# REVIEW AND UPDATE
# --------------------------------------------------

@app.route("/review/<int:invoice_id>", methods=["GET", "POST"])
def review_invoice(invoice_id):

    invoice = db.get_invoice(invoice_id)

    if invoice is None:
        flash("Invoice record not found.")
        return redirect(url_for("home"))

    if request.method == "POST":

        form_data = {
            "vendor": request.form.get(
                "vendor", ""
            ).strip(),

            "invoice_number": request.form.get(
                "invoice_number", ""
            ).strip(),

            "invoice_date": request.form.get(
                "invoice_date", ""
            ).strip(),

            "due_date": request.form.get(
                "due_date", ""
            ).strip(),

            "bill_to_name": request.form.get(
                "bill_to_name", ""
            ).strip(),

            "bill_to_address": request.form.get(
                "bill_to_address", ""
            ).strip(),

            "subtotal": parse_amount(
                request.form.get("subtotal")
            ),

            "tax": parse_amount(
                request.form.get("tax")
            ),

            "total": parse_amount(
                request.form.get("total")
            )
        }

        form_data = validate_invoice(form_data)
        errors = form_data["validation_errors"]

        original_errors = safe_json(
            invoice["validation_errors"],
            []
        )

        for warning in original_errors:

            if (
                "Multiple invoices detected" in warning
                and warning not in errors
            ):
                errors.append(warning)

        duplicate = db.find_duplicate(
            form_data.get("vendor"),
            form_data.get("invoice_number"),
            exclude_id=invoice_id
        )

        if duplicate:

            duplicate_warning = (
                f"Possible duplicate of invoice record #{duplicate['id']}."
            )

            if duplicate_warning not in errors:
                errors.append(duplicate_warning)

            form_data["status"] = "DUPLICATE - REVIEW REQUIRED"

        elif errors:
            form_data["status"] = "REVIEW REQUIRED"

        else:
            form_data["status"] = "REVIEWED"

        form_data["validation_errors"] = json.dumps(
            errors,
            ensure_ascii=False
        )

        updated = db.update_invoice(invoice_id, form_data)

        if updated:

            if form_data["status"] == "REVIEWED":
                flash("Invoice reviewed and saved successfully.")
            else:
                flash(
                    "Invoice details saved. Please resolve the "
                    "remaining validation warnings."
                )

        else:
            flash("No invoice record was updated.")

        return redirect(
            url_for(
                "review_invoice",
                invoice_id=invoice_id
            )
        )

    invoice = serialize_invoice(invoice)

    return render_template(
        "review.html",
        invoice=invoice
    )


# --------------------------------------------------
# FILE SIZE ERROR
# --------------------------------------------------

@app.errorhandler(413)
def file_too_large(error):

    flash("File is too large. Maximum allowed size is 10 MB.")

    return redirect(url_for("home"))


# --------------------------------------------------
# APPLICATION ERROR
# --------------------------------------------------

@app.errorhandler(500)
def internal_server_error(error):

    app.logger.exception("Internal server error")

    flash("An unexpected error occurred. Please try again.")

    return redirect(url_for("home"))


# --------------------------------------------------
# RUN
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
