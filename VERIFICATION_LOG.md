
# Verification Log

Record actual test results here. Do not mark a test passed until it has been run.

| Test | Input | Expected Result | Actual Result |
|---|---|---|---|
| 1 | Text-based PDF invoice | Extract available fields | Pending |
| 2 | Scanned PDF invoice | OCR extracts readable text | Pending |
| 3 | JPG invoice | OCR extracts readable text | Pending |
| 4 | PNG invoice | OCR extracts readable text | Pending |
| 5 | Unsupported TXT file | Upload rejected | Pending |
| 6 | File larger than 10 MB | Upload rejected | Pending |
| 7 | Duplicate vendor and invoice number | Duplicate warning | Pending |
| 8 | Invoice with missing total | Human review required | Pending |
| 9 | Invoice with mismatched subtotal and tax | Validation warning | Pending |

## Manual Verification Notes

For each invoice:
- Compare extracted values with the original document.
- Record incorrect or missing fields.
- Record whether the validation warning was correct.
- Update the actual result after testing.
