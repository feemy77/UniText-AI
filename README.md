# UniText-AI (Document & Text Intelligence Platform)

A full-stack document processing and text intelligence application built with FastAPI (Backend) and Streamlit (Frontend), integrated with Google GenAI (Gemini 3.1 Flash Lite).

## Features

- **Document Parsing:** Extracts text, tables, and embedded images from `.pdf` and `.docx` files while preserving structure and formatting.
- **Enterprise Translation:** Handles long multi-page documents via chunking (3,000 chars/chunk). Automatically reverses table columns for Right-to-Left (RTL) languages like Urdu and Arabic so tables read naturally.
- **Grammar & Spell Checking:** Intelligent proofreading with detailed error reports. Preserves intentional error examples, Roman Urdu text, currencies, and dates.
- **Text Rewriting & Paraphrasing:** Adjusts tone (Professional, Casual, Rewrite, Shorten, Expand) while keeping Markdown tables and headers intact.
- **Document Q&A:** Grounded question answering strictly based on document content with automatic page citations and metadata deduction.
- **Entity & Data Extraction:** Extracts entities (People, Organizations, Locations, Dates, Contacts, Amounts) into a structured table.
- **Content Generation:** Converts raw documents into Executive Briefs, Meeting Notes, or structured FAQs.
- **PII Masking:** Detects and redacts sensitive data (CNIC, phone numbers, emails, passwords) with `[REDACTED]`.
- **PDF Export:** Allows downloading processed results as styled PDF files using `pdfkit` and `wkhtmltopdf`.

## Prerequisites & Downloads

Before setting up the project, make sure you have the following installed on your system:

### 1. Python
- Recommended version: Python 3.10 or higher.
- Verify installation:
  ```bash
  python --version
  ```

### 2. wkhtmltopdf (Required for PDF Export)
- Download the installer from the official website:
  [https://wkhtmltopdf.org/downloads.html](https://wkhtmltopdf.org/downloads.html)
- Run the installer and install it to the default path:
  `C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe`
- *Note:* The application checks this exact path to generate styled PDF reports.

### 3. Google Gemini API Key
- Create a free or pay-as-you-go API key from Google AI Studio:
  [https://aistudio.google.com/](https://aistudio.google.com/)


## Setup & Installation

Follow these steps to set up the project locally:

### Step 1: Open the Project Directory
Navigate to the project folder in your terminal:
```bash
cd UniText-AI
```

### Step 2: Set Up a Virtual Environment (Recommended)
Create and activate an isolated Python environment:
```bash
# Windows
python -m venv venv
.\venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Required Dependencies
Install the required libraries using `pip`:
```bash
pip install -r requirements.txt
pip install pymupdf markdown pdfkit
```

### Step 4: Configure Environment Variables
Create a file named `.env` in the root of the project directory and add your Gemini API key:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```

---

## How to Run the Application

This system uses a decoupled Client-Server architecture. You need to run both the FastAPI backend and the Streamlit frontend in separate terminal windows.

### Terminal 1: Start the Backend (FastAPI)
Run the backend server using Uvicorn:
```bash
uvicorn main:app --reload
```
- The backend API will start on: `http://127.0.0.1:8000`
- Interactive API documentation (Swagger) is available at: `http://127.0.0.1:8000/docs`

### Terminal 2: Start the Frontend (Streamlit)
Open a second terminal window, activate your environment, and run:
```bash
streamlit run app.py
```
- The UI will automatically open in your default browser at: `http://localhost:8501`


## Project Structure

```text
UniText-AI/
|-- app.py                     # Streamlit frontend UI and PDF rendering
|-- main.py                    # FastAPI server and API route handlers
|-- requirements.txt           # Python dependencies
|-- .env                       # API keys and environment configurations
|-- config/
|   `-- settings.py            # Global project configurations
|-- services/
|   |-- ai/
|   |   |-- base_provider.py   # Abstract AI interface
|   |   `-- gemini_provider.py # Google GenAI implementation with auto-retry
|   `-- documents/
|       |-- text_extractor.py  # PDF and DOCX text, table, and image extraction
|       `-- docx_handler.py    # DOCX structure reconstruction
`-- features/
    |-- rewriting.py           # Paraphrase and rewriting engine
    |-- grammar.py             # Grammar correction and reporting
    |-- translation.py         # Multi-language translation with RTL table alignment
    |-- summarization.py       # Document summarizer (Brief, Standard, Detailed)
    |-- qa.py                  # Grounded Q&A engine
    |-- extraction.py          # Structured entity extractor
    |-- classification.py      # Category and tag classifier
    |-- generation.py          # FAQs and Executive Briefs generator
    `-- security.py            # PII detection and redaction
```

## Troubleshooting

- **PDF Export Error:** If PDF generation fails, check that `wkhtmltopdf.exe` is installed at `C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe`.
- **429 / 503 API High Demand:** The backend includes a 3-attempt exponential backoff retry loop. If you experience persistent rate limits, check your Gemini API quota in Google AI Studio.
- **Port In Use:** If port 8000 or 8501 is busy, specify an alternative port:
  ```bash
  uvicorn main:app --port 8001
  streamlit run app.py --server.port 8502
  ```