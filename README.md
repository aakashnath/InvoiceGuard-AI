

# 🛡️ InvoiceGuard-AI

An intelligent, web-based **Invoice Processing and Validation System** built using **Python, Flask, SQLite, PyMuPDF, Tesseract OCR, HTML5, CSS3, and JavaScript**.

InvoiceGuard-AI is designed to simplify invoice processing by extracting important information from uploaded invoice documents, identifying potential duplicate invoices, detecting multiple invoices within a document, and validating extracted invoice data.

The application supports PDF and image-based invoice uploads and provides a human review interface where users can inspect extracted information. It also includes invoice history management, allowing users to delete individual invoice records or clear the complete invoice history.

## ✨ Features

### 📄 Invoice Upload and Processing
- Upload invoices in PDF, PNG, JPG, and JPEG formats.
- Support for multiple-page PDF documents.
- Maximum upload file size of 10 MB.
- Automatic invoice data extraction.
- OCR-based text extraction using Tesseract.
- Page-wise document processing.

### 🔍 Invoice Data Extraction
- Extract vendor name and invoice number.
- Extract invoice date and due date.
- Extract billing name and billing address.
- Extract subtotal, tax, and total amount.
- Extract invoice line items.
- Retrieve extracted document text.

### ⚠️ Invoice Detection and Validation
- Detect potential duplicate invoices.
- Identify multiple invoices within a single document.
- Check for missing invoice information.
- Validate invoice amount consistency.
- Identify subtotal, tax, and total mismatches.
- Report validation issues for human review.

### 👀 Human Review
- Review extracted invoice information.
- Display invoice details and line items.
- Inspect validation results.
- Review potential duplicate and multiple-invoice detection results.

### 🗄️ Invoice History Management
- Store invoice records using SQLite.
- Display previously uploaded invoice records.
- Open individual invoice records for review.
- Delete individual invoice records.
- Clear all invoice history using the Clear All option.
- Display confirmation prompts before deleting records.
- Remove associated uploaded files when they are no longer referenced by other invoice records.

### 🎨 User Interface
- Clean and responsive web interface.
- Interactive file upload functionality.
- Confirmation dialogs for destructive actions.
- Organized invoice history and review pages.

## 🛠️ Technologies

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| SQLite | Database management |
| PyMuPDF | PDF text extraction and processing |
| Tesseract OCR | Optical Character Recognition |
| Pytesseract | Python integration with Tesseract OCR |
| Pillow | Image processing |
| HTML5 | Webpage structure |
| CSS3 | Styling and layout |
| JavaScript | Frontend interactions |
| Git & GitHub | Version control |

## 📂 Project Structure

```text
InvoiceGuard-AI/
│
├── app.py
├── config.py
├── requirements.txt
├── .gitignore
├── README.md
├── QUESTIONS_AND_ASSUMPTIONS.md
├── VERIFICATION_LOG.md
│
├── database/
│   └── db.py
│
├── services/
│   ├── invoice_extractor.py
│   └── validator.py
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── script.js
│
├── templates/
│   ├── index.html
│   └── review.html
│
└── tests/
    └── test_validator.py
```

## 📄 Invoice Processing

The application allows users to upload invoice documents in supported formats.

The invoice extraction service processes uploaded documents and attempts to retrieve important information.

Extracted information includes:

- Vendor name
- Invoice number
- Invoice date
- Due date
- Billing name
- Billing address
- Subtotal amount
- Tax amount
- Total amount
- Invoice line items
- Extracted document text

For scanned documents and image-based invoices, the application uses Optical Character Recognition (OCR) to extract text.

## 🔍 Duplicate Invoice Detection

InvoiceGuard-AI includes duplicate invoice detection to help identify invoices that may have already been submitted.

The application checks invoice information to identify potential duplicate records and helps reduce the risk of processing the same invoice more than once.

## 📑 Multiple Invoice Detection

A single uploaded document may contain more than one invoice.

The application includes page-wise invoice processing to identify documents containing multiple invoices and extract their information separately where possible.

## ✅ Invoice Validation

The validation service checks extracted invoice information and identifies potential issues.

Validation includes:

- Checking for missing invoice numbers.
- Checking required invoice information.
- Validating invoice amount consistency.
- Identifying subtotal, tax, and total mismatches.
- Reporting validation issues for review.

The validation process helps identify incomplete or inconsistent invoice information before further processing.

## 👀 Human Review

Automated extraction is not always perfect, especially when dealing with scanned documents, different invoice layouts, or poor-quality images.

The application provides a human review interface where extracted invoice information and validation results can be inspected.

This helps users review the extracted information instead of relying entirely on automated processing.

## 🗄️ Database Management

The application uses **SQLite** to store invoice-related information.

Database functionality includes:

- Invoice record storage.
- Extracted invoice information.
- Billing information.
- Invoice amount details.
- Invoice review data.
- Individual invoice record deletion.
- Complete invoice history deletion.

The database is initialized by the application when required.

## 🧹 Invoice History Management

InvoiceGuard-AI provides options to manage stored invoice records.

**Delete Individual Invoice**

Users can delete a specific invoice from the Invoice History section. A confirmation prompt is displayed before the deletion is processed.

**Clear All Invoice History**

Users can use the Clear All option to remove all stored invoice records. A confirmation prompt is displayed before proceeding.

The application also attempts to remove associated uploaded documents when they are no longer referenced by other invoice records.

**Note:** These actions permanently delete the selected records and cannot be undone through the application.

## 🖥️ Application Screenshots

### 1. Homepage – Invoice Upload and History

![InvoiceGuard-AI Homepage](screenshots/homepage.png)

### 2. Invoice Review – Extracted Information and Validation

![InvoiceGuard-AI Invoice Review](screenshots/invoice-review.png)

## 🚀 How to Run the Project

### 1. Clone the Repository

```bash
git clone https://github.com/aakashnath/InvoiceGuard-AI.git
```

### 2. Open the Project Folder

```bash
cd InvoiceGuard-AI
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Install Dependencies

**Windows PowerShell:**

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 5. Install Tesseract OCR

Install Tesseract OCR on your system.

Official repository:

https://github.com/tesseract-ocr/tesseract

Make sure the Tesseract executable path is correctly configured in the project configuration.

### 6. Run the Application

```powershell
.\venv\Scripts\python.exe app.py
```

### 7. Open in Browser

Visit:

```text
http://127.0.0.1:5000/
```

## 🧪 Testing

The project includes unit tests for invoice validation.

Run the tests using:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

The tests cover validation scenarios such as:

- Missing invoice number.
- Invoice total mismatch.
- Invoice validation checks.

## 🔐 File Upload and Processing

The application supports the following file formats:

| File Format | Supported |
|---|---|
| PDF | Yes |
| PNG | Yes |
| JPG | Yes |
| JPEG | Yes |

**Maximum upload size:** 10 MB

Uploaded documents are processed locally by the application.

This project is intended as a local demonstration and development application, not a production-ready invoice processing service.

## 🎯 Project Objective

The objective of InvoiceGuard-AI is to develop a practical invoice processing and validation system that helps simplify invoice data extraction, identify potential duplicate submissions, detect multiple invoices, and highlight inconsistencies in extracted information.

The project demonstrates the practical implementation of document processing, OCR integration, backend development, database operations, data validation, file management, and human-in-the-loop review.

## 📚 Learning Outcomes

- Python backend development.
- Flask application development.
- PDF document processing.
- Optical Character Recognition (OCR).
- Tesseract OCR integration.
- Image processing using Pillow.
- Invoice data extraction.
- Text processing and regular expressions.
- SQLite database operations.
- Data validation techniques.
- Duplicate detection.
- Multiple invoice detection.
- File upload and deletion handling.
- Database record management.
- Unit testing.
- HTML and CSS frontend development.
- JavaScript frontend interactions.
- Git and GitHub version control.

## 🔮 Future Improvements

- 🤖 AI-powered invoice data extraction.
- 📊 Advanced invoice analytics dashboard.
- 📧 Email notifications for invoice review.
- 📁 Export extracted invoice data to Excel and CSV.
- 🔍 Advanced duplicate detection techniques.
- 🧠 Improved OCR accuracy for complex invoice layouts.
- 🔗 Integration with accounting and ERP systems.
- 🔐 Enhanced authentication and user management.
- ☁️ Cloud-based invoice processing.

## 📄 License

This project is licensed under the MIT License.

See the [LICENSE](LICENSE) file for details.

## 👨‍💻 Created By

**Aakash Nath**

**B.Tech in Information Technology**  
Government College of Engineering and Leather Technology, Kolkata

**GitHub:** [github.com/aakashnath](https://github.com/aakashnath)

**Project Repository:** [InvoiceGuard-AI](https://github.com/aakashnath/InvoiceGuard-AI)

## ⭐ Support

If you find this project useful, consider giving it a ⭐ on GitHub.

---

**Built with ❤️ using Python, Flask, SQLite, PyMuPDF, Tesseract OCR, HTML, CSS & JavaScript.**

