import pymupdf
import io
import re
import os
import base64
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
        
        output_folder = os.path.abspath("static/images")
        os.makedirs(output_folder, exist_ok=True)
        docx_img_counter = 0

        for block in iter_block_items(doc):
            if isinstance(block, Paragraph):
                # 🚀 DOCX GRAPH / IMAGE EXTRACTION
                img_tags = []
                drawings = block._element.xpath('.//w:drawing')
                if drawings:
                    for blip in block._element.xpath('.//a:blip'):
                        embed_id = blip.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed')
                        if embed_id and embed_id in doc.part.related_parts:
                            part = doc.part.related_parts[embed_id]
                            img_bytes = part.blob
                            ct = getattr(part, 'content_type', 'image/png')
                            img_ext = ct.split('/')[-1] if '/' in ct else 'png'
                            if img_ext == 'jpeg': img_ext = 'jpg'
                            
                            docx_img_counter += 1
                            img_filename = f"docx_graph_{docx_img_counter}.{img_ext}"
                            img_filepath = os.path.join(output_folder, img_filename)
                            with open(img_filepath, "wb") as f:
                                f.write(img_bytes)
                                
                            b64_str = base64.b64encode(img_bytes).decode('utf-8')
                            img_tags.append(f"\n![Graph](data:image/{img_ext};base64,{b64_str})\n\n")

                text = block.text.strip()
                if not text:
                    if img_tags:
                        md_content.extend(img_tags)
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
                    
                if img_tags:
                    md_content.extend(img_tags)
                    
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

        # 🚀 FIX: Absolute Path - Taake PDF Generator tasveer dhoond sakay
        output_folder = os.path.abspath("static/images")
        os.makedirs(output_folder, exist_ok=True)

        for i, page in enumerate(doc):
            tables = page.find_tables()
            table_bboxes = [t.bbox for t in tables.tables] if tables.tables else []
            blocks = page.get_text("dict")["blocks"]
            items = []
            
            # 🚀 VECTOR CHART DETECTION (Jab chart drawings se bana ho, raster image na ho)
            figure_regions = []
            drawings = page.get_drawings()
            if drawings:
                markers = []
                for b in blocks:
                    if b.get('type') == 0:
                        txt = " ".join([s['text'] for l in b['lines'] for s in l['spans']]).strip()
                        if re.match(r'^(?:Figure|Fig\.?|Chart|Graph|Diagram|شکل)\s*\d*[:\.\-]', txt, re.IGNORECASE):
                            markers.append(('figure', txt, b['bbox']))
                        elif b['lines'][0]['spans'][0].get('size', 0) >= 14 or (b['lines'][0]['spans'][0].get('flags', 0) & 16 and len(txt) < 80 and not txt.startswith('Table')):
                            markers.append(('heading', txt, b['bbox']))

                for m_idx, m in enumerate(markers):
                    if m[0] == 'figure':
                        cap_bbox = m[2]
                        y_start = cap_bbox[3]
                        y_end = page.rect.height
                        if m_idx + 1 < len(markers):
                            y_end = markers[m_idx + 1][2][1]
                        
                        matching_drawings = [d['rect'] for d in drawings if d['rect'].y0 >= y_start - 10 and d['rect'].y1 <= y_end + 10]
                        if matching_drawings:
                            chart_rect = pymupdf.Rect()
                            for r in matching_drawings:
                                chart_rect.include_rect(r)
                            for b in blocks:
                                if b.get('type') == 0:
                                    b_rect = pymupdf.Rect(b['bbox'])
                                    if b_rect.y0 >= y_start and b_rect.y1 <= y_end:
                                        chart_rect.include_rect(b_rect)
                            
                            chart_rect.x0 = max(0, chart_rect.x0 - 10)
                            chart_rect.x1 = min(page.rect.width, chart_rect.x1 + 10)
                            chart_rect.y0 = max(y_start, chart_rect.y0 - 2)
                            chart_rect.y1 = min(y_end, chart_rect.y1 + 5)
                            
                            if chart_rect.width > 50 and chart_rect.height > 50:
                                pix = page.get_pixmap(clip=chart_rect, dpi=150)
                                img_bytes = pix.tobytes("png")
                                b64_data = base64.b64encode(img_bytes).decode('utf-8')
                                img_filename = f"vector_chart_page{i + 1}_{len(figure_regions)}.png"
                                img_filepath = os.path.join(output_folder, img_filename)
                                with open(img_filepath, "wb") as f:
                                    f.write(img_bytes)
                                figure_regions.append({
                                    'bbox': (chart_rect.x0, chart_rect.y0, chart_rect.x1, chart_rect.y1),
                                    'path': img_filepath,
                                    'b64': b64_data,
                                    'ext': 'png'
                                })


            for b in blocks:
                if b.get('type') == 0: 
                    b_bbox = b['bbox']
                    is_in_table = False
                    for t_bbox in table_bboxes:
                        if (b_bbox[0] < t_bbox[2] and b_bbox[2] > t_bbox[0] and
                            b_bbox[1] < t_bbox[3] and b_bbox[3] > t_bbox[1]):
                            is_in_table = True
                            break
                    is_in_chart = False
                    for cr in figure_regions:
                        c_bbox = cr['bbox']
                        if (b_bbox[0] >= c_bbox[0] - 5 and b_bbox[2] <= c_bbox[2] + 5 and
                            b_bbox[1] >= c_bbox[1] - 2 and b_bbox[3] <= c_bbox[3] + 5):
                            is_in_chart = True
                            break
                    if not is_in_table and not is_in_chart:
                        items.append({'type': 'text', 'bbox': b_bbox, 'block': b})

            # Vector charts ko as image items add karein
            for cr in figure_regions:
                items.append({'type': 'image', 'bbox': cr['bbox'], 'path': cr['path'], 'b64': cr['b64'], 'ext': cr['ext']})

            # 🚀 GRAPH SAVING LOGIC (Raster Images with Base64)
            image_list = page.get_images(full=True)
            for img_index, img in enumerate(image_list):
                xref = img[0]
                try:
                    rects = page.get_image_rects(xref)
                    bbox = rects[0] if rects else (0, 0, 0, 0)
                    
                    # 🚀 SKIP FULL-PAGE BACKGROUND / STATIONERY TEMPLATE IMAGES & TINY ICONS
                    r_w = abs(bbox[2] - bbox[0])
                    r_h = abs(bbox[3] - bbox[1])
                    page_w, page_h = page.rect.width, page.rect.height
                    if (r_w * r_h) > (0.45 * page_w * page_h) or (r_w > 0.75 * page_w and r_h > 0.75 * page_h):
                        continue
                    if r_w < 20 and r_h < 20:
                        continue
                    
                    base_image = doc.extract_image(xref)
                    img_bytes = base_image["image"]
                    img_ext = base_image["ext"]
                    b64_data = base64.b64encode(img_bytes).decode('utf-8')
                    
                    img_filename = f"graph_page{i + 1}_{img_index}.{img_ext}"
                    img_filepath = os.path.join(output_folder, img_filename)
                    
                    with open(img_filepath, "wb") as f:
                        f.write(img_bytes)
                    
                    items.append({'type': 'image', 'bbox': bbox, 'path': img_filepath, 'b64': b64_data, 'ext': img_ext})
                except Exception as e:
                    pass
                        
            if tables.tables:
                for table in tables.tables:
                    items.append({'type': 'table', 'bbox': table.bbox, 'table': table})
                    
            items.sort(key=lambda x: x['bbox'][1])
            
            for item in items:
                if item['type'] == 'text':
                    b = item['block']
                    lines = b.get('lines', [])
                    if not lines:
                        continue
                    
                    parsed_lines = []
                    for line in lines:
                        line_text = ""
                        line_is_bold = False
                        line_max_size = 0.0
                        for span in line['spans']:
                            stext = span['text']
                            sfont = span.get('font', '').lower()
                            ssize = span.get('size', 0.0)
                            
                            if ssize > line_max_size:
                                line_max_size = ssize
                            if "bold" in sfont:
                                line_is_bold = True
                                
                            # Convert ZapfDingbats / Symbol bullet glyphs to real bullet dots
                            if 'dingbat' in sfont or 'symbol' in sfont:
                                if stext.strip() in ['G', 'l', 'n', 'u', 'v', 'w', 'x', 'o', 'q', '§', '¨']:
                                    stext = '• '
                            line_text += stext
                            
                        clean_l = line_text.strip()
                        if not clean_l:
                            continue
                            
                        # Fallback for bullet symbol mapped to G
                        if clean_l == 'G' or clean_l.startswith('G '):
                            clean_l = '• ' + clean_l[1:].strip()
                            
                        parsed_lines.append({
                            'text': clean_l,
                            'is_bold': line_is_bold,
                            'size': line_max_size
                        })
                    
                    if not parsed_lines:
                        continue
                        
                    # Handle case where bullet symbol is on its own line (e.g. line 0: '•', line 1: text)
                    consolidated = []
                    idx = 0
                    while idx < len(parsed_lines):
                        curr = parsed_lines[idx]
                        if curr['text'] in ['•', '• ']:
                            if idx + 1 < len(parsed_lines):
                                nxt = parsed_lines[idx + 1]
                                consolidated.append({
                                    'text': f"• {nxt['text'].lstrip('•*- ')}",
                                    'is_bold': nxt['is_bold'],
                                    'size': nxt['size']
                                })
                                idx += 2
                                continue
                        consolidated.append(curr)
                        idx += 1
                    
                    # Group and format lines in this block
                    grouped_paragraphs = []
                    current_group = []
                    
                    for pl in consolidated:
                        p_text = pl['text']
                        if "Test Document | Page" in p_text or "ٹیکسٹ چیکر اور سپورٹ مینیجر" in p_text:
                            continue
                        if re.match(r'^Page\s+\d+$', p_text, re.IGNORECASE) or re.match(r'^صفحہ\s+\d+$', p_text):
                            continue
                            
                        is_main_heading = pl['size'] >= 20.0 or (pl['is_bold'] and pl['size'] >= 18.0)
                        is_sub_heading = pl['is_bold'] and pl['size'] >= 13.0 and len(p_text) < 120
                        is_bullet = p_text.startswith(('•', '*', '-'))
                        
                        if is_main_heading:
                            if current_group:
                                grouped_paragraphs.append(" ".join(current_group))
                                current_group = []
                            grouped_paragraphs.append(f"\n# {p_text}\n")
                        elif is_sub_heading:
                            if current_group:
                                grouped_paragraphs.append(" ".join(current_group))
                                current_group = []
                            grouped_paragraphs.append(f"\n## {p_text}\n")
                        elif is_bullet:
                            if current_group:
                                grouped_paragraphs.append(" ".join(current_group))
                                current_group = []
                            grouped_paragraphs.append(f"• {p_text.lstrip('•*- ')}")
                        else:
                            current_group.append(p_text)
                    
                    if current_group:
                        grouped_paragraphs.append(" ".join(current_group))
                        
                    for gp in grouped_paragraphs:
                        if gp.startswith(('\n#', '\n##')):
                            md_content.append(gp)
                        elif gp.startswith('•'):
                            md_content.append(f"{gp}\n")
                        else:
                            md_content.append(f"{gp}\n\n")
                            
                elif item['type'] == 'table':
                    md_content.append("\n")
                    table_data = item['table'].extract()
                    for r_idx, row in enumerate(table_data):
                        cleaned_row = [str(cell).strip().replace('\n', ' ') if cell is not None else "" for cell in row]
                        md_content.append("| " + " | ".join(cleaned_row) + " |\n")
                        if r_idx == 0:
                            md_content.append("|" + "|".join(["---" for _ in cleaned_row]) + "|\n")
                    md_content.append("\n")

                elif item['type'] == 'image':
                    # 🚀 Base64 Data URI taake browser aur PDF dono mein foran render ho
                    b64_str = item.get('b64')
                    img_ext = item.get('ext', 'png')
                    if b64_str:
                        md_content.append(f"\n![Graph](data:image/{img_ext};base64,{b64_str})\n\n")
                    else:
                        safe_path = item["path"].replace('\\', '/')
                        md_content.append(f"\n![Graph](file:///{safe_path})\n\n")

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

def get_document_page_count(filename: str, file_bytes: bytes) -> int:
    """Accurately calculates real physical pages for PDF and Word documents without modifying document text."""
    ext = filename.lower()
    if ext.endswith(".pdf"):
        try:
            import pymupdf
            doc = pymupdf.open(stream=file_bytes, filetype="pdf")
            count = len(doc)
            doc.close()
            return max(1, count)
        except Exception:
            return 1
    elif ext.endswith(".docx"):
        try:
            import zipfile, xml.etree.ElementTree as ET, io
            with zipfile.ZipFile(io.BytesIO(file_bytes)) as z:
                app_pages = 0
                if 'docProps/app.xml' in z.namelist():
                    root = ET.fromstring(z.read('docProps/app.xml'))
                    for elem in root.iter():
                        if elem.tag.endswith('Pages'):
                            try:
                                app_pages = int(elem.text.strip())
                            except Exception:
                                pass
                br_pages = 0
                if 'word/document.xml' in z.namelist():
                    doc_xml = z.read('word/document.xml').decode('utf-8', errors='ignore')
                    breaks = len(re.findall(r'<w:br[^>]+w:type=[\'"]page[\'"]', doc_xml))
                    rendered = len(re.findall(r'<w:lastRenderedPageBreak', doc_xml))
                    br_pages = (breaks + 1) if breaks > 0 else (rendered + 1 if rendered > 0 else 1)
                return max(app_pages, br_pages, 1)
        except Exception:
            pass
        return 1
    return 1