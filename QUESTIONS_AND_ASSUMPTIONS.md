
# Questions and Assumptions

## Assumptions

1. The application accepts PDF, JPG and PNG invoices.
2. The maximum upload size is 10 MB.
3. Invoice data is extracted locally using PDF text extraction and Tesseract OCR.
4. Extracted information may contain errors and must be checked by a human.
5. Duplicate detection uses vendor name and invoice number.
6. SQLite is used for local data storage.
7. The first version does not automatically approve or pay invoices.

## Questions for the Customer

1. Should duplicate detection consider only the same vendor and invoice number?
2. Which date formats and currencies should be supported?
3. Are there standard invoice templates used by suppliers?
4. Should line items be extracted into individual product, quantity and price fields?
5. Should reviewed invoices require a separate approval role?

## Current Limitations

- OCR accuracy depends on scan quality and document resolution.
- Extraction patterns are currently tailored to supported invoice layouts.
- Different suppliers may use different invoice structures, so extraction results require human verification.
- PDF processing currently treats each page as a separate invoice.
- Multi-page invoices and multiple invoices printed on a single page are not fully supported.
- Duplicate detection uses vendor name and invoice number.
- File content verification and production-grade security need further work.
- The application does not connect to a payment system.
- The application is intended for local demonstration and is not a production accounting system.