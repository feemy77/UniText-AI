import io
import docx

def extract_from_docx(file_bytes: bytes) -> str:
    try:
        docx_file = io.BytesIO(file_bytes)
        doc = docx.Document(docx_file)
        text = [paragraph.text for paragraph in doc.paragraphs]
        return "\n".join(text)
    except Exception as e:
        raise ValueError(f"Failed to process DOCX document: {str(e)}")