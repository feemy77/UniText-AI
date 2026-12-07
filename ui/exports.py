"""Export & clipboard helpers (PDF, DOCX, CSV, and one-click Copy button)."""

import csv
import io
import json
import re
import markdown
import pdfkit
import streamlit as st
import streamlit.components.v1 as components
from ui.samples import is_rtl_content


def rows_to_csv_bytes(rows: list[dict]) -> bytes:
    """Serialize a list of row dicts to UTF-8 BOM CSV bytes without pandas."""
    if not rows:
        return b""
    fieldnames = list(dict.fromkeys(k for row in rows for k in row.keys()))
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8-sig")


def markdown_table_to_csv_bytes(md_text: str) -> bytes:
    """Extract markdown table rows into UTF-8 BOM CSV bytes, or fallback to plain text."""
    table_lines = [
        l.strip() for l in md_text.splitlines()
        if l.strip().startswith("|") and l.strip().endswith("|")
    ]
    if not table_lines:
        return md_text.encode("utf-8-sig")
    csv_buf = io.StringIO()
    writer = csv.writer(csv_buf)
    for tl in table_lines:
        if not re.match(r"^\|[\s\-:|]+\|$", tl):
            cells = [c.strip() for c in tl.strip("|").split("|")]
            writer.writerow(cells)
    val = csv_buf.getvalue()
    return val.encode("utf-8-sig") if val else md_text.encode("utf-8-sig")


def preprocess_markdown_tables(text: str) -> str:
    """Repair broken markdown table syntax and ensure blank line spacing before tables."""
    if not text:
        return text
    lines = text.split("\n")
    cleaned_lines = []

    for line in lines:
        s_line = line.strip()
        if s_line == "|" and cleaned_lines and cleaned_lines[-1].strip().startswith("|"):
            cleaned_lines[-1] = cleaned_lines[-1].rstrip() + " |"
            continue

        if cleaned_lines and cleaned_lines[-1].strip().startswith("|") and not cleaned_lines[-1].strip().endswith("|"):
            if s_line.endswith("|"):
                cleaned_lines[-1] = cleaned_lines[-1].rstrip() + " " + s_line
                continue
            elif s_line == "|":
                cleaned_lines[-1] = cleaned_lines[-1].rstrip() + " |"
                continue

        if s_line.startswith("|") and cleaned_lines:
            prev_s = cleaned_lines[-1].strip()
            if prev_s and not prev_s.startswith("|"):
                cleaned_lines.append("")

        cleaned_lines.append(line)

    return "\n".join(cleaned_lines)


def create_pdf(md_text: str, target_lang: str | None = None) -> bytes:
    """Convert Markdown text into a styled PDF byte stream with RTL and LTR support."""
    if not md_text or not md_text.strip():
        return b""

    md_text = preprocess_markdown_tables(md_text)
    html_content = markdown.markdown(md_text, extensions=["tables", "fenced_code", "nl2br"])
    html_content = re.sub(r"<svg[^>]*>.*?</svg>", "", html_content, flags=re.DOTALL)

    is_rtl = is_rtl_content(md_text, target_lang)
    table_dir = "rtl" if is_rtl else "ltr"
    text_align = "right" if is_rtl else "left"
    body_dir = "rtl" if is_rtl else "ltr"
    font_stack = (
        "'Jameel Noori Nastaleeq', 'Urdu Typesetting', 'Arabic Typesetting', 'Segoe UI', 'Tahoma', 'Arial', sans-serif"
        if is_rtl
        else "'Segoe UI', 'Arial', 'Helvetica', sans-serif"
    )
    font_size = "13.5pt" if is_rtl else "11.5pt"
    line_h = "1.8" if is_rtl else "1.6"

    full_html = f"""
    <!DOCTYPE html>
    <html {'dir="rtl" lang="ur"' if is_rtl else 'dir="ltr" lang="en"'}>
    <head>
        <meta charset="utf-8">
        <style>
            @page {{ size: A4 portrait; margin: 1.5cm; }}
            body {{
                font-family: {font_stack};
                font-size: {font_size};
                line-height: {line_h};
                color: #222;
                direction: {body_dir};
                text-align: {text_align};
            }}
            p {{
                margin-bottom: 0.7em;
                margin-top: 0;
                direction: {body_dir};
                text-align: {text_align};
            }}
            table {{
                border-collapse: collapse;
                width: 100%;
                margin-top: 14px;
                margin-bottom: 22px;
                direction: {table_dir};
                text-align: {text_align};
                page-break-inside: auto;
            }}
            tr {{ page-break-inside: avoid !important; page-break-after: auto; }}
            thead {{ display: table-header-group; }}
            th, td {{
                border: 1px solid #777;
                padding: 9px 12px;
                text-align: {text_align};
                direction: {table_dir};
                vertical-align: top;
            }}
            th {{ background-color: #f2f4f7; font-weight: bold; text-align: {text_align}; }}
            h1 {{ font-size: 24pt; font-weight: bold; margin-top: 20px; margin-bottom: 12px; page-break-after: avoid; direction: {body_dir}; text-align: {text_align}; }}
            h2 {{ font-size: 19pt; font-weight: bold; margin-top: 18px; margin-bottom: 10px; page-break-after: avoid; direction: {body_dir}; text-align: {text_align}; }}
            h3 {{ font-size: 15pt; font-weight: bold; margin-top: 14px; margin-bottom: 8px; page-break-after: avoid; direction: {body_dir}; text-align: {text_align}; }}
            ul, ol {{
                direction: {body_dir};
                text-align: {text_align};
                padding-right: {'25px' if is_rtl else '0'};
                padding-left: {'0' if is_rtl else '25px'};
                margin-top: 6px;
                margin-bottom: 12px;
            }}
            li {{ margin-bottom: 6px; direction: {body_dir}; text-align: {text_align}; }}
            blockquote {{
                border-{'right' if is_rtl else 'left'}: 4px solid #4F46E5;
                border-{'left' if is_rtl else 'right'}: none;
                padding-{'right' if is_rtl else 'left'}: 14px;
                padding-{'left' if is_rtl else 'right'}: 0;
                margin: 12px 0;
                color: #555;
                font-style: italic;
            }}
            pre {{ background-color: #f4f4f4; padding: 12px; border-radius: 6px; direction: ltr; text-align: left; }}
            code {{ font-family: monospace; }}
            img {{ max-width: 85%; max-height: 380px; height: auto; display: block; margin: 15px auto; border-radius: 4px; }}
            svg {{ display: none !important; }}
        </style>
    </head>
    <body dir="{body_dir}">
        {html_content}
    </body>
    </html>
    """

    try:
        options = {
            "encoding": "UTF-8",
            "enable-local-file-access": None,
            "quiet": "",
        }
        path_wkhtmltopdf = r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
        config = pdfkit.configuration(wkhtmltopdf=path_wkhtmltopdf)
        return pdfkit.from_string(full_html, False, options=options, configuration=config)
    except Exception:
        return b""


def create_docx(md_text: str, target_lang: str | None = None) -> bytes:
    """Convert Markdown text into a Microsoft Word (.docx) byte stream with RTL/LTR support."""
    if not md_text or not md_text.strip():
        return b""

    import docx
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml import parse_xml
    from docx.oxml.ns import nsdecls

    doc = docx.Document()
    is_rtl = is_rtl_content(md_text, target_lang)

    lines = md_text.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue

        if line.startswith("#"):
            h_match = re.match(r"^(#{1,6})\s*(.*)", line)
            if h_match:
                level = min(len(h_match.group(1)), 3)
                title_text = h_match.group(2).strip()
                p = doc.add_heading(title_text, level=level)
                if is_rtl:
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                    p._p.get_or_add_pPr().append(parse_xml(f'<w:bidi {nsdecls("w")}/>'))
                i += 1
                continue

        if line.startswith("|") and line.endswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                table_lines.append(lines[i].strip())
                i += 1

            data_rows = []
            for t_line in table_lines:
                if re.match(r"^\|[\s\-:|]+\|$", t_line):
                    continue
                cells = [c.strip() for c in t_line.strip("|").split("|")]
                data_rows.append(cells)

            if data_rows:
                num_cols = max(len(r) for r in data_rows)
                t = doc.add_table(rows=len(data_rows), cols=num_cols)
                t.style = "Table Grid"
                t.alignment = WD_TABLE_ALIGNMENT.CENTER
                if is_rtl:
                    t._tbl.tblPr.append(parse_xml(f'<w:bidiVisual {nsdecls("w")}/>'))

                for r_idx, row in enumerate(data_rows):
                    for c_idx, cell_text in enumerate(row):
                        if c_idx < num_cols:
                            cell = t.cell(r_idx, c_idx)
                            cell.text = cell_text
                            p = cell.paragraphs[0]
                            if is_rtl:
                                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                                p._p.get_or_add_pPr().append(parse_xml(f'<w:bidi {nsdecls("w")}/>'))
            continue

        if line.startswith(("•", "-", "*")):
            bullet_body = re.sub(r"^[•\-\*]\s*", "", line).strip()
            p = doc.add_paragraph(bullet_body, style="List Bullet")
            if is_rtl:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                p._p.get_or_add_pPr().append(parse_xml(f'<w:bidi {nsdecls("w")}/>'))
            i += 1
            continue

        p = doc.add_paragraph(line)
        if is_rtl:
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            p._p.get_or_add_pPr().append(parse_xml(f'<w:bidi {nsdecls("w")}/>'))
        i += 1

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def render_copy_button(text: str, label: str = "📋 Copy Result", key: str = "copy_btn"):
    """Render a reliable one-click clipboard copy button using HTML/JS."""
    safe_json = json.dumps(text or "")
    btn_id = re.sub(r"[^a-zA-Z0-9_]", "_", key)
    html = f"""
    <div style="margin:0; padding:0;">
      <button id="{btn_id}" onclick="copyText_{btn_id}()"
        style="
          width:100%;
          padding:0.48rem 0.9rem;
          border-radius:10px;
          border:1px solid rgba(99,102,241,0.35);
          background:rgba(79,70,229,0.12);
          color:#4F46E5;
          font-family: 'Segoe UI', sans-serif;
          font-size:0.86rem;
          font-weight:600;
          cursor:pointer;
          transition:all 0.15s ease;
        "
        onmouseover="this.style.background='rgba(79,70,229,0.22)'"
        onmouseout="this.style.background='rgba(79,70,229,0.12)'"
      >{label}</button>
    </div>
    <script>
      function copyText_{btn_id}() {{
        const txt = {safe_json};
        navigator.clipboard.writeText(txt).then(() => {{
          const btn = document.getElementById("{btn_id}");
          const orig = btn.innerText;
          btn.innerText = "✓ Copied to Clipboard!";
          btn.style.background = "rgba(16,185,129,0.18)";
          btn.style.color = "#059669";
          btn.style.borderColor = "rgba(16,185,129,0.4)";
          setTimeout(() => {{
            btn.innerText = orig;
            btn.style.background = "rgba(79,70,229,0.12)";
            btn.style.color = "#4F46E5";
            btn.style.borderColor = "rgba(99,102,241,0.35)";
          }}, 1800);
        }});
      }}
    </script>
    """
    components.html(html, height=44)
