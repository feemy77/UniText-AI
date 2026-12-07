from docx import Document
from docx.document import Document as _Document
from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl
from docx.table import _Cell, Table
from docx.text.paragraph import Paragraph

def iter_block_items(parent):
    """Yields paragraphs and tables in their exact document order."""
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

def parse_docx_structure(file_path: str) -> list:
    """Parses DOCX into a structured JSON-like representation."""
    doc = Document(file_path)
    structure = []
    
    for block in iter_block_items(doc):
        if isinstance(block, Paragraph):
            if block.text.strip():
                structure.append({
                    "type": "heading" if block.style.name.startswith("Heading") else "paragraph",
                    "style": block.style.name,
                    "text": block.text.strip()
                })
        elif isinstance(block, Table):
            table_data = []
            for row in block.rows:
                row_data = [cell.text.strip() for cell in row.cells]
                table_data.append(row_data)
            structure.append({
                "type": "table",
                "rows": table_data
            })
            
    return structure

def reconstruct_docx(structure: list, output_path: str):
    """Builds a real, editable DOCX file from the translated structure."""
    doc = Document()
    
    for item in structure:
        if item["type"] in ["paragraph", "heading"]:
            p = doc.add_paragraph(item["text"])
            try:
                p.style = item["style"]
            except KeyError:
                pass
                
        elif item["type"] == "table":
            rows = item["rows"]
            if not rows: continue
            
            table = doc.add_table(rows=len(rows), cols=len(rows[0]))
            table.style = 'Table Grid'
            for i, row_data in enumerate(rows):
                for j, cell_text in enumerate(row_data):
                    table.cell(i, j).text = cell_text
                    
    doc.save(output_path)