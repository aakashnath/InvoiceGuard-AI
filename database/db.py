import os
import sqlite3
from contextlib import contextmanager

from config import DATABASE_PATH


@contextmanager
def get_connection():
    database_dir = os.path.dirname(DATABASE_PATH)

    if database_dir:
        os.makedirs(database_dir, exist_ok=True)

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

def init_db():
    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                vendor TEXT,
                invoice_number TEXT,
                invoice_date TEXT,
                due_date TEXT,
                bill_to_name TEXT,
                bill_to_address TEXT,
                subtotal REAL,
                tax REAL,
                total REAL,
                line_items TEXT,
                extracted_text TEXT,
                status TEXT DEFAULT 'REVIEW REQUIRED',
                validation_errors TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Safely add missing columns to an existing database.
        # Existing invoice records are preserved.

        existing_columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(invoices)"
            ).fetchall()
        }

        new_columns = {
            "bill_to_name": "TEXT",
            "bill_to_address": "TEXT",
            "due_date": "TEXT",
            "line_items": "TEXT",
            "extracted_text": "TEXT",
            "status": "TEXT DEFAULT 'REVIEW REQUIRED'",
            "validation_errors": "TEXT"
        }

        for column, column_type in new_columns.items():

            if column not in existing_columns:

                conn.execute(
                    f"ALTER TABLE invoices ADD COLUMN {column} {column_type}"
                )

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_invoice_duplicate
            ON invoices(vendor, invoice_number)
        """)


# --------------------------------------------------
# SAVE INVOICE
# --------------------------------------------------

def save_invoice(data):

    with get_connection() as conn:

        cursor = conn.execute("""
            INSERT INTO invoices (
                filename,
                vendor,
                invoice_number,
                invoice_date,
                due_date,
                bill_to_name,
                bill_to_address,
                subtotal,
                tax,
                total,
                line_items,
                extracted_text,
                status,
                validation_errors
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data.get("filename"),
            data.get("vendor"),
            data.get("invoice_number"),
            data.get("invoice_date"),
            data.get("due_date"),
            data.get("bill_to_name"),
            data.get("bill_to_address"),
            data.get("subtotal"),
            data.get("tax"),
            data.get("total"),
            data.get("line_items", "[]"),
            data.get("extracted_text", ""),
            data.get("status", "REVIEW REQUIRED"),
            data.get("validation_errors", "[]")
        ))

        return cursor.lastrowid


# --------------------------------------------------
# DUPLICATE DETECTION
# --------------------------------------------------

def find_duplicate(vendor, invoice_number, exclude_id=None):

    if not vendor or not invoice_number:
        return None

    query = """
        SELECT id, filename, vendor, invoice_number
        FROM invoices
        WHERE LOWER(TRIM(vendor)) = LOWER(TRIM(?))
        AND LOWER(TRIM(invoice_number)) = LOWER(TRIM(?))
    """

    params = [vendor, invoice_number]

    if exclude_id is not None:

        query += " AND id != ?"
        params.append(exclude_id)

    query += " ORDER BY id ASC LIMIT 1"

    with get_connection() as conn:

        return conn.execute(
            query,
            params
        ).fetchone()


# --------------------------------------------------
# GET SINGLE INVOICE
# --------------------------------------------------

def get_invoice(invoice_id):

    with get_connection() as conn:

        return conn.execute(
            "SELECT * FROM invoices WHERE id = ?",
            (invoice_id,)
        ).fetchone()


# --------------------------------------------------
# GET ALL INVOICES
# --------------------------------------------------

def get_all_invoices():

    with get_connection() as conn:

        return conn.execute(
            "SELECT * FROM invoices ORDER BY id DESC"
        ).fetchall()


# --------------------------------------------------
# UPDATE INVOICE
# --------------------------------------------------

def update_invoice(invoice_id, data):

    with get_connection() as conn:

        cursor = conn.execute("""
            UPDATE invoices
            SET vendor = ?,
                invoice_number = ?,
                invoice_date = ?,
                due_date = ?,
                bill_to_name = ?,
                bill_to_address = ?,
                subtotal = ?,
                tax = ?,
                total = ?,
                status = ?,
                validation_errors = ?
            WHERE id = ?
        """, (
            data.get("vendor"),
            data.get("invoice_number"),
            data.get("invoice_date"),
            data.get("due_date"),
            data.get("bill_to_name"),
            data.get("bill_to_address"),
            data.get("subtotal"),
            data.get("tax"),
            data.get("total"),
            data.get("status"),
            data.get("validation_errors", "[]"),
            invoice_id
        ))

        return cursor.rowcount