import pymupdf
import io
import re
import os
from docx import Document
from docx.document import Document as _Document
from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl
from docx.table import _Cell, Table
from docx.text.paragraph import Paragraph

def iter_block_items(parent):
    if isinstance(parent, _Document):
        parent_elm = parent.element.body
    elif isinstance(parent, _Cell):
        parent_elm = parent._tc
    else:
        raise ValueError("Unsupported document element")

    for child in parent_elm.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, parent)
        elif isinstance(child, CT_Tbl):
            yield Table(child, parent)

def extract_docx_to_markdown(file_bytes: bytes) -> str:
    try:
        doc = Document(io.BytesIO(file_bytes))
        md_content = []

        for block in iter_block_items(doc):
            if isinstance(block, Paragraph):
                text = block.text.strip()
                if not text:
                    continue
                if "Test Document | Page" in text or "ٹیکسٹ چیکر اور سپورٹ مینیجر" in text:
                    continue
                
                style_name = block.style.name.lower()
                if style_name.startswith('heading'):
                    match = re.search(r'\d+', style_name)
                    level = int(match.group()) if match else 3
                    md_content.append(f"\n{'#' * level} {text}\n")
                else:
                    md_content.append(f"{text}\n")
                    
            elif isinstance(block, Table):
                md_content.append("\n") 
                for i, row in enumerate(block.rows):
                    row_data = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                    md_content.append("| " + " | ".join(row_data) + " |\n")
                    
                    if i == 0:
                        md_content.append("|" + "|".join(["---" for _ in row_data]) + "|\n")
                md_content.append("\n") 
                
        return "".join(md_content)
    except Exception as e:
        raise RuntimeError(f"DOCX Extraction Failed: {str(e)}")

def extract_pdf_with_metadata(file_bytes: bytes) -> dict:
    try:
        doc = pymupdf.open(stream=file_bytes, filetype="pdf")
        total_pages = len(doc)
        md_content = []
        
        output_folder = "static/images"
        os.makedirs(output_folder, exist_ok=True)

        for i, page in enumerate(doc):
            tables = page.find_tables()
            table_bboxes = [t.bbox for t in tables.tables] if tables.tables else []
            
            blocks = page.get_text("dict")["blocks"]
            items = []
            
            for b in blocks:
                if b.get('type') == 0: 
                    b_bbox = b['bbox']
                    is_in_table = False
                    for t_bbox in table_bboxes:
                        if (b_bbox[0] < t_bbox[2] and b_bbox[2] > t_bbox[0] and
                            b_bbox[1] < t_bbox[3] and b_bbox[3] > t_bbox[1]):
                            is_in_table = True
                            break
                    if not is_in_table:
                        items.append({'type': 'text', 'bbox': b_bbox, 'block': b})
                # Type 1 = Image/Graph
                elif b.get('type') == 1: 
                    items.append({'type': 'image', 'bbox': b['bbox'], 'block': b})
                        
            if tables.tables:
                for table in tables.tables:
                    items.append({'type': 'table', 'bbox': table.bbox, 'table': table})
                    
            items.sort(key=lambda x: x['bbox'][1])
            
            for img_counter, item in enumerate(items):
                if item['type'] == 'text':
                    text = ""
                    is_bold = False
                    for line in item['block']['lines']:
                        for span in line['spans']:
                            text += span['text'] + " "
                            if "bold" in span['font'].lower():
                                is_bold = True
                    text = text.strip()
                    if text:
                        if "Test Document | Page" in text or "ٹیکسٹ چیکر اور سپورٹ مینیجر" in text:
                            continue
                        if re.match(r'^Page\s+\d+$', text, re.IGNORECASE) or re.match(r'^صفحہ\s+\d+$', text):
                            continue
                            
                        if is_bold and len(text) < 100:
                            md_content.append(f"\n## {text}\n")
                        else:
                            md_content.append(f"{text}\n")
                            
                elif item['type'] == 'table':
                    md_content.append("\n")
                    table_data = item['table'].extract()
                    for r_idx, row in enumerate(table_data):
                        cleaned_row = [str(cell).strip().replace('\n', ' ') if cell is not None else "" for cell in row]
                        md_content.append("| " + " | ".join(cleaned_row) + " |\n")
                        if r_idx == 0:
                            md_content.append("|" + "|".join(["---" for _ in cleaned_row]) + "|\n")
                    md_content.append("\n")

                # Asli Image ko save kar ke Markdown link lagana
                elif item['type'] == 'image':
                    try:
                        img_bytes = item['block']['image']
                        img_ext = item['block'].get('ext', 'png')
                        img_filename = f"graph_page{i + 1}_{img_counter}.{img_ext}"
                        img_filepath = os.path.join(output_folder, img_filename)
                        
                        with open(img_filepath, "wb") as f:
                            f.write(img_bytes)
                            
                        md_content.append(f"\n![Graph](/{output_folder}/{img_filename})\n\n")
                    except Exception:
                        md_content.append("\n![Graph/Image]\n\n")

        doc.close()
        return {
            "total_pages": total_pages,
            "text": "".join(md_content)
        }
    except Exception as e:
        raise RuntimeError(f"PDF Extraction Failed: {str(e)}")

def _strip_rendering_artifacts(text: str) -> str:
    if not text:
        return text
    cleaned = re.sub(r'(?<=[a-zA-Z])svg(?=\s|$)', '', text)
    cleaned = re.sub(r'(?<!\S)svg(?!\S)', '', cleaned)
    cleaned = re.sub(r'[ \t]+\n', '\n', cleaned)
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
    return cleaned

def extract_text_from_file(filename: str, file_bytes: bytes) -> str:
    ext = filename.lower()
    if ext.endswith(".pdf"):
        result = extract_pdf_with_metadata(file_bytes)
        raw = result["text"]
    elif ext.endswith(".docx"):
        raw = extract_docx_to_markdown(file_bytes)
    else:
        raw = file_bytes.decode("utf-8", errors="ignore")

    raw = _strip_rendering_artifacts(raw)
    raw = re.sub(r'(?im)^-{2,}\s*Page\s+\d+\s*-{2,}\s*\n?', '', raw)
    raw = re.sub(r'(?im)^-{2,}\s*صفحہ\s+\d+\s*-{2,}\s*\n?', '', raw)
    return raw.strip()