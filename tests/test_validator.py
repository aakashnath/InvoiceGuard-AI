
import unittest
from services.validator import validate_invoice


class InvoiceValidatorTests(unittest.TestCase):

    def test_valid_invoice(self):
        data = {
            "vendor": "ABC Traders",
            "invoice_number": "INV-101",
            "invoice_date": "12/12/2026",
            "subtotal": 1000.0,
            "tax": 180.0,
            "total": 1180.0
        }

        result = validate_invoice(data)
        self.assertEqual(result["validation_errors"], [])

    def test_missing_invoice_number(self):
        data = {
            "vendor": "ABC Traders",
            "invoice_number": None,
            "invoice_date": "12/12/2026",
            "total": 1000.0
        }

        result = validate_invoice(data)
        self.assertTrue(
            any("Invoice number" in error
                for error in result["validation_errors"])
        )

    def test_total_mismatch(self):
        data = {
            "vendor": "ABC Traders",
            "invoice_number": "INV-101",
            "invoice_date": "12/12/2026",
            "subtotal": 1000.0,
            "tax": 180.0,
            "total": 1200.0
        }

        result = validate_invoice(data)
        self.assertTrue(
            any("does not match" in error
                for error in result["validation_errors"])
        )


if __name__ == "__main__":
    unittest.main()
