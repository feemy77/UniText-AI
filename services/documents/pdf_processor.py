import io
import logging
from pypdf import PdfReader

# Suppress harmless pypdf "Ignoring wrong pointing object" warnings
logging.getLogger("pypdf").setLevel(logging.ERROR)

def extract_from_pdf(file_bytes: bytes) -> str:
    try:
        pdf_file = io.BytesIO(file_bytes)
        reader = PdfReader(pdf_file)
        text = [page.extract_text() for page in reader.pages if page.extract_text()]
        return "\n".join(text)
    except Exception as e:
        raise ValueError(f"Failed to process PDF document: {str(e)}")