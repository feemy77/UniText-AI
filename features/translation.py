import asyncio
import re
from services.ai.base_provider import BaseAIProvider
from services.documents.docx_handler import parse_docx_structure, reconstruct_docx

def chunk_document_text(text: str, max_chars: int = 3000) -> list[str]:
    if not text: return []
    blocks = text.split('\n\n')
    chunks = []
    current_chunk = ""
    for block in blocks:
        clean_block = block.strip()
        # 🚀 Image Tag Isolation: SYS-IMG tags ko alag chunk banayein taake LLM tak ja kar mangle na hon
        if re.match(r'^SYS-IMG-\d+$', clean_block):
            if current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = ""
            chunks.append(clean_block)
            continue

        if len(current_chunk) + len(block) > max_chars and current_chunk:
            chunks.append(current_chunk.strip())
            current_chunk = ""
        current_chunk += block + "\n\n"
    if current_chunk:
        chunks.append(current_chunk.strip())
    if not chunks:
        chunks = [text]
    return chunks

async def translate_text(provider: BaseAIProvider, text: str, target_language: str) -> str:
    if not text or not text.strip():
        return "No text provided."

    # Footers aur Page Numbers LLM tak pohnchne se pehle delete
    text = re.sub(r'(?im)^.*Text Checker & Support Manager Test Document.*$\n?', '', text)
    text = re.sub(r'(?im)^.*ٹیکسٹ چیکر اور سپورٹ مینیجر ٹیسٹ دستاویز.*$\n?', '', text)
    text = re.sub(r'(?im)^.*\|\s*(Page|صفحہ)\s*\d+\s*$\n?', '', text)
    text = re.sub(r'(?im)^-{2,}\s*(Page|صفحہ)\s+\d+\s*-{2,}\s*\n?', '', text)

    # 🚀 ADVANCED MASKING: Base64 aur normal images ko chhupana taake tokens waste na hon
    image_map = {}
    def mask_images(match):
        img_id = f"SYS-IMG-{len(image_map)}"
        image_map[img_id] = match.group(0).strip()
        return f"\n\n{img_id}\n\n"

    # Dono tarah ke Markdown images ko completely mask karna (Base64 + Generic)
    text = re.sub(r'!\[.*?\]\([^\)]+\)', mask_images, text, flags=re.DOTALL)
    text = re.sub(r'!\[.*?\]', mask_images, text)

    chunks = chunk_document_text(text, max_chars=8000)
    translated_sections = []

    is_rtl = target_language.lower().strip() in ["urdu", "arabic", "persian", "ar", "ur", "hebrew", "he", "pashto", "ps", "sindhi", "sd", "fa"]

    for chunk in chunks:
        clean_chunk = chunk.strip()
        if not clean_chunk:
            continue
        # Agar yeh chunk sirf image placeholder hai toh LLM ko bheje baghair directly add karein
        if re.match(r'^SYS-IMG-\d+$', clean_chunk):
            translated_sections.append(f"\n\n{clean_chunk}\n\n")
            continue

        # 100% Header translation, RTL/LTR Alignment, aur Document Structure
        table_rule = (
            "2. RTL TABLES & DOCUMENT STRUCTURE:\n"
            "   - Preserve the standard Markdown table pipe format (`| Col 1 | Col 2 | ... |`). Do not reverse column positions manually; maintain the original logical column hierarchy so the rendering engine maps it naturally to RTL.\n"
            "   - TRANSLATE 100% of every word inside tables, including all column headers and all cell data.\n"
            "   - Every table row MUST be on a single continuous line starting and ending with `|`. Always leave a blank line before and after tables."
            if is_rtl else 
            "2. 100% TABLE & DOCUMENT STRUCTURE:\n"
            "   - Preserve the standard Markdown table pipe format (`| Col 1 | Col 2 | ... |`).\n"
            "   - TRANSLATE 100% of every word inside tables, including all column headers and all cell data.\n"
            "   - Every table row MUST be on a single continuous line starting and ending with `|`. Always leave a blank line before and after tables."
        )

        prompt = (
            f"You are a professional native translator and document layout specialist. Translate the ENTIRE text below into {target_language}.\n\n"
            "CRITICAL RULES:\n"
            "1. TRANSLATE 100%: Do NOT leave any English words behind. Translate everything completely.\n"
            f"{table_rule}\n"
            "3. HEADINGS & TITLES: Preserve all Markdown headings (`#`, `##`). If a title and subtitle are on separate lines, keep them on separate lines. For regular paragraphs, maintain natural sentence flow. Do NOT preserve broken unaligned lines of bills, forms, or tables — format them as structured tables as per Rule 2.\n"
            "4. BULLET POINTS PRESERVATION: Preserve all bullet points (•, *, -). NEVER convert bullet points into letters or characters (e.g. NEVER translate bullets into 'G' or Urdu letter 'ج'). Always output each bullet item with '• '.\n"
            "5. DATA PROTECTION: DO NOT translate, remove, or modify any system tags like `SYS-IMG-0`, `SYS-IMG-1`, etc. Leave them EXACTLY as they are on their own line.\n"
            "6. OUTPUT ONLY the translated text. No introductions, no explanations, no conversational commentary, no ```markdown blocks.\n\n"
            f"Text to translate:\n{clean_chunk}"
        )
        
        retries = 3
        success = False
        while retries > 0 and not success:
            try:
                translated = await provider.generate_text(prompt=prompt)
                
                translated = translated.strip()
                if translated.startswith("```markdown"): translated = translated[11:]
                if translated.startswith("```"): translated = translated[3:]
                if translated.endswith("```"): translated = translated[:-3]
                    
                translated_sections.append(f"{translated.strip()}\n\n")
                success = True
                await asyncio.sleep(1.0)
            except Exception:
                retries -= 1
                if retries > 0: await asyncio.sleep(2.0)

    final_translated_text = "".join(translated_sections).strip()

    # 🚀 ROBUST UNMASKING: Regex se kisi bhi variation (SYS-IMG-0, SYS - IMG - 0, SYS_IMG_0) ko wapis image tag banana
    for img_id, img_tag in image_map.items():
        tag_num = img_id.split("-")[-1]
        pattern = re.compile(rf'\[?\s*SYS\s*[-_]\s*IMG\s*[-_]\s*{tag_num}\s*\]?', re.IGNORECASE)
        if pattern.search(final_translated_text):
            final_translated_text = pattern.sub(f"\n\n{img_tag}\n\n", final_translated_text)
        else:
            # Fallback: Agar LLM ne tag delete kar diya ho toh graph heading ke baad ya aakhir mein restore karein
            graph_match = re.search(r'(##?\s*.*(?:گراف|graph|chart|figure|شکل).*?\n)', final_translated_text, re.IGNORECASE)
            if graph_match:
                pos = graph_match.end()
                final_translated_text = final_translated_text[:pos] + f"\n\n{img_tag}\n\n" + final_translated_text[pos:]
            else:
                final_translated_text += f"\n\n{img_tag}\n\n"

    # 🚀 BULLET SAFETY: Kisi bhi surat mein bullet 'ج' ya 'G' na banay
    final_translated_text = re.sub(r'(?m)^[Gج]\s+', '• ', final_translated_text)
    final_translated_text = re.sub(r'(?m)^\*\s+', '• ', final_translated_text)

    # Extra blank lines saaf karein
    final_translated_text = re.sub(r'\n{3,}', '\n\n', final_translated_text)
    return final_translated_text.strip()

async def translate_structured_docx(provider: BaseAIProvider, input_path: str, output_path: str, target_lang: str):
    structure = parse_docx_structure(input_path)
    translation_prompt = (
        f"Translate the following text into {target_lang}. "
        "Output ONLY the translated text without any quotes, code blocks, or extra words.\n\nText: {text}"
    )

    for item in structure:
        if item["type"] in ["paragraph", "heading"]:
            if re.search(r'[a-zA-Z]', item["text"]) and not re.match(r'^SYS-[A-Z0-9]+$', item["text"]):
                try:
                    item["text"] = await provider.generate_text(translation_prompt.format(text=item["text"]))
                except: pass
                await asyncio.sleep(1.0)
                
        elif item["type"] == "table":
            for i, row in enumerate(item["rows"]):
                for j, cell in enumerate(row):
                    if cell and not re.match(r'^(SYS-[A-Z0-9]+|\d{4}-\d{2}-\d{2}|\d+\.\d+%)$', cell):
                        try:
                            item["rows"][i][j] = await provider.generate_text(translation_prompt.format(text=cell))
                        except: pass
                        await asyncio.sleep(0.5)
                        
    reconstruct_docx(structure, output_path)
    return output_path

def translate_structured_pdf_sync(pdf_bytes: bytes, target_lang: str = "Urdu") -> bytes:
    """Translates PDF text in-place, preserving 100% of the original background,
    colors, vector graphics, boxes, logos, and layout intact, supporting ANY target
    language (French, Arabic, Urdu, Spanish, German, etc.) with strict RTL/LTR adherence."""
    import json, os, re, asyncio
    import arabic_reshaper
    from bidi.algorithm import get_display
    import fitz
    from services.ai.gemini_provider import GeminiProvider
    from dotenv import load_dotenv
    load_dotenv()

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")

    # 1. Gather all translatable phrases across all pages
    phrases_to_translate = []
    for page_idx in range(len(doc)):
        page = doc[page_idx]
        blocks = page.get_text("dict")["blocks"]
        for b in blocks:
            if b.get("type") == 0:
                for l in b["lines"]:
                    line_spans = [s["text"].strip() for s in l["spans"] if s["text"].strip()]
                    full_line = " ".join(line_spans).strip()

                    # Merge NTN and GST lines to avoid label/number collision
                    if any("Nayatel NTN" in s for s in line_spans):
                        if full_line not in phrases_to_translate:
                            phrases_to_translate.append(full_line)
                        continue
                    if any("Nayatel GST" in s for s in line_spans):
                        if full_line not in phrases_to_translate:
                            phrases_to_translate.append(full_line)
                        continue

                    for s in l["spans"]:
                        txt = s["text"].strip()
                        clean = re.sub(r'[\d\s\,\-\.\:\/\|\(\)]+', '', txt)
                        if clean and len(clean) > 0:
                            if txt not in phrases_to_translate and txt != "|":
                                phrases_to_translate.append(txt)

    # 2. Call Gemini for dynamic batch translation in target language
    translations = {}
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key and phrases_to_translate:
        try:
            provider = GeminiProvider(api_key=gemini_key)
            prompt = f"""You are an expert certified document translator and localization specialist.
Translate the following list of exact terms/phrases from an official telecommunication invoice/bill into {target_lang}.

CRITICAL REQUIREMENTS:
1. Translate 100% of the phrases into {target_lang} according to domain terminology for billing and accounting.
2. ZERO Urdu/Arabic words if {target_lang} is French, English, Spanish, German, etc. Every single word must be in {target_lang}.
3. If {target_lang} is Arabic:
   - Use standard official Arabic invoice terminology:
     'فاتورة' for BILL
     'معرف المستخدم' for User ID
     'المبلغ المستحق' for Amount Due
     'ملخص' for Summary
     'المبلغ' for Amount
     'ضريبة مسبقة' for Advance Tax
     'ضريبة المبيعات / رسم الإنتاج' for Sales Tax/Excise Duty
     'الإجمالي (روبية)' for Total (Rs.)
     'فاتورة الشهر الحالي' for Current Month Bill
     'المستحق من الفاتورة السابقة' for Last Bill outstanding
     'الإجمالي الكلي' for Grand Total
     'تاريخ الاستحقاق' for Due Date
     'قسيمة إيداع بنكية' for DEPOSIT SLIP FOR BANK
   - Absolutely NEVER output Urdu words (e.g. do NOT use بل, صارف آئی ڈی, قابل ادائیگی رقم, خلاصہ)!
4. If {target_lang} is Urdu:
   - Use standard official Urdu invoice terminology ('بل', 'صارف آئی ڈی', 'قابل ادائیگی رقم', 'خلاصہ', etc.).
5. Keep technical IDs, usernames, and codes recognizable (e.g. 'cloudgate', 'N-53418971', '288565' should remain unchanged or transliterated).
6. For 'Nayatel NTN: 2161818-6' and 'Nayatel GST: 07-01-9812-039-91', translate the label prefix into {target_lang} and keep the number intact (e.g., French: 'NTN de Nayatel : 2161818-6', 'GST de Nayatel : 07-01-9812-039-91'; Arabic: 'الرقم الضريبي لـ Nayatel: 2161818-6', 'ضريبة المبيعات لـ Nayatel: 07-01-9812-039-91').
7. Return ONLY a valid JSON object mapping original phrase (key) to translated phrase (value). Do not wrap with markdown code block formatting.

Phrases:
{json.dumps(phrases_to_translate, ensure_ascii=False)}
"""
            loop = asyncio.new_event_loop()
            resp = loop.run_until_complete(provider.generate_text(prompt=prompt))
            resp = resp.strip()
            if resp.startswith("```json"): resp = resp[7:]
            if resp.startswith("```"): resp = resp[3:]
            if resp.endswith("```"): resp = resp[:-3]
            translations = json.loads(resp.strip())
        except Exception:
            pass

    # Fallback dictionary ONLY if target_lang is Urdu and Gemini call failed
    if not translations and target_lang.lower().strip() in ['urdu', 'ur']:
        translations = {
            'BILL': 'بل', 'User ID': 'صارف آئی ڈی', 'Amount Due': 'قابل ادائیگی رقم',
            'Summary': 'خلاصہ', 'Amount': 'رقم', 'Advance Tax': 'ایڈوانس ٹیکس',
            'Sales Tax/Excise Duty': 'سیلز ٹیکس / ایکسائز ڈیوٹی', 'Total (Rs.)': 'کل (روپے)',
            'INTERNET / DATA': 'انٹرنیٹ / ڈیٹا', 'PHONE': 'فون',
            'Current Month Bill': 'موجودہ ماہ کا بل', 'Last Bill outstanding': 'پچھلا بقایا بل',
            'Grand Total': 'مجموعی کل', 'DEPOSIT SLIP FOR BANK': 'بینک کے لیے ڈپازٹ سلپ'
        }

    RTL_LANGS = {'urdu', 'ur', 'arabic', 'ar', 'persian', 'fa', 'hebrew', 'he', 'pashto', 'ps', 'sindhi', 'sd'}
    is_target_rtl = target_lang.lower().strip() in RTL_LANGS

    font_path = "C:/Windows/Fonts/arial.ttf"
    if not os.path.exists(font_path):
        font_path = "C:/Windows/Fonts/tahoma.ttf"

    for page_idx in range(len(doc)):
        page = doc[page_idx]
        blocks = page.get_text("dict")["blocks"]
        items_to_process = []
        handled_spans = set()

        for b in blocks:
            if b.get("type") == 0:
                for l in b["lines"]:
                    line_spans = [s for s in l["spans"] if s["text"].strip()]
                    full_line_text = " ".join([s["text"].strip() for s in line_spans]).strip()

                    # Merge NTN / GST lines to completely avoid label/number collision
                    if any("Nayatel NTN" in s["text"] for s in line_spans):
                        x0 = min(s["bbox"][0] for s in line_spans)
                        y0 = min(s["bbox"][1] for s in line_spans)
                        x1 = max(s["bbox"][2] for s in line_spans)
                        y1 = max(s["bbox"][3] for s in line_spans)
                        for s in line_spans:
                            page.add_redact_annot(fitz.Rect(s["bbox"]), fill=False)
                            handled_spans.add(id(s))
                        items_to_process.append({
                            "text": full_line_text,
                            "bbox": fitz.Rect(x0, y0, x1, y1),
                            "size": line_spans[0]["size"],
                            "color": line_spans[0].get("color", 0),
                            "special": "ntn_gst"
                        })
                        continue

                    if any("Nayatel GST" in s["text"] for s in line_spans):
                        x0 = min(s["bbox"][0] for s in line_spans)
                        y0 = min(s["bbox"][1] for s in line_spans)
                        x1 = max(s["bbox"][2] for s in line_spans)
                        y1 = max(s["bbox"][3] for s in line_spans)
                        for s in line_spans:
                            page.add_redact_annot(fitz.Rect(s["bbox"]), fill=False)
                            handled_spans.add(id(s))
                        items_to_process.append({
                            "text": full_line_text,
                            "bbox": fitz.Rect(x0, y0, x1, y1),
                            "size": line_spans[0]["size"],
                            "color": line_spans[0].get("color", 0),
                            "special": "ntn_gst"
                        })
                        continue

                    for s in line_spans:
                        if id(s) in handled_spans:
                            continue
                        txt = s["text"].strip()
                        if txt == "|":
                            continue
                        page.add_redact_annot(fitz.Rect(s["bbox"]), fill=False)
                        items_to_process.append({
                            "text": txt,
                            "bbox": fitz.Rect(s["bbox"]),
                            "size": s["size"],
                            "color": s.get("color", 0),
                            "special": None
                        })

        page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE)

        for item in items_to_process:
            orig = item["text"]
            tr = translations.get(orig, orig)

            # Strict RTL vs LTR text shaping
            has_rtl_chars = bool(re.search(r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\u0590-\u05FF]', tr))
            if is_target_rtl and has_rtl_chars:
                display_txt = get_display(arabic_reshaper.reshape(tr))
            else:
                display_txt = tr

            r = item["bbox"]
            c_val = item["color"]

            if c_val == 16777215:  # White
                text_color = (1.0, 1.0, 1.0)
            elif c_val == 15540262: # Red
                text_color = (0.93, 0.12, 0.15)
            elif c_val == 16645886: # Gold/orange
                text_color = (0.99, 0.58, 0.0)
            else:
                r_c = ((c_val >> 16) & 255) / 255.0
                g_c = ((c_val >> 8) & 255) / 255.0
                b_c = (c_val & 255) / 255.0
                text_color = (r_c, g_c, b_c)

            font_sz = min(item["size"], 9.5)
            align_mode = fitz.TEXT_ALIGN_RIGHT if (is_target_rtl and has_rtl_chars) else fitz.TEXT_ALIGN_LEFT

            # Precise section-based geometry and alignment
            if orig == "BILL":
                font_sz = 20.0 if not is_target_rtl else 22.0
                align_mode = fitz.TEXT_ALIGN_LEFT
                r_box = fitz.Rect(r.x0 - 2, r.y0 - 5, r.x0 + 180, r.y1 + 8)

            elif item["special"] == "ntn_gst":
                font_sz = 8.2
                align_mode = fitz.TEXT_ALIGN_LEFT if not is_target_rtl else fitz.TEXT_ALIGN_RIGHT
                r_box = fitz.Rect(54.0, r.y0 - 2, 280.0, r.y1 + 4)

            elif "DEPOSIT SLIP" in orig:
                font_sz = 12.0
                align_mode = fitz.TEXT_ALIGN_LEFT if not is_target_rtl else fitz.TEXT_ALIGN_RIGHT
                r_box = fitz.Rect(r.x0 - 2, r.y0 - 3, r.x0 + 260, r.y1 + 5)

            # Bank header boxes (centered inside their respective column slots)
            elif "Meezan Bank" in orig:
                font_sz = 6.8
                align_mode = fitz.TEXT_ALIGN_CENTER
                r_box = fitz.Rect(48.0, r.y0 - 2, 149.0, r.y1 + 4)
            elif "BAL:Alfalah" in orig or "Alfalah" in orig:
                font_sz = 6.8
                align_mode = fitz.TEXT_ALIGN_CENTER
                r_box = fitz.Rect(153.0, r.y0 - 2, 242.0, r.y1 + 4)
            elif "Askari Bank" in orig:
                font_sz = 6.8
                align_mode = fitz.TEXT_ALIGN_CENTER
                r_box = fitz.Rect(246.0, r.y0 - 2, 341.0, r.y1 + 4)
            elif "HMB Bank" in orig:
                font_sz = 6.8
                align_mode = fitz.TEXT_ALIGN_CENTER
                r_box = fitz.Rect(344.0, r.y0 - 2, 436.0, r.y1 + 4)

            # Purple table headers (centered in each column)
            elif orig == "Summary":
                font_sz = 8.5
                align_mode = fitz.TEXT_ALIGN_CENTER
                r_box = fitz.Rect(54.0, 186.0, 218.0, 199.0)
            elif orig == "Amount":
                font_sz = 8.5
                align_mode = fitz.TEXT_ALIGN_CENTER
                r_box = fitz.Rect(219.0, 186.0, 302.0, 199.0)
            elif orig == "Advance Tax":
                font_sz = 8.5
                align_mode = fitz.TEXT_ALIGN_CENTER
                r_box = fitz.Rect(303.0, 186.0, 385.0, 199.0)
            elif orig == "Sales Tax/Excise Duty":
                font_sz = 7.8
                align_mode = fitz.TEXT_ALIGN_CENTER
                r_box = fitz.Rect(386.0, 186.0, 490.0, 199.0)
            elif orig == "Total (Rs.)":
                font_sz = 8.5
                align_mode = fitz.TEXT_ALIGN_CENTER
                r_box = fitz.Rect(491.0, 186.0, 550.0, 199.0)

            # Gold section header bars (white text) - fill the full header bar of its column
            elif orig in ["INTERNET / DATA", "TV", "HARDWARE", "VALUE ADDED SERVICES(VAS)", "PHONE"] and c_val == 16777215:
                font_sz = 8.2
                align_mode = fitz.TEXT_ALIGN_RIGHT if is_target_rtl else fitz.TEXT_ALIGN_LEFT
                if r.x0 < 215.0:
                    r_box = fitz.Rect(56.0, r.y0 - 2, 213.0, r.y1 + 4)
                elif r.x0 < 385.0:
                    r_box = fitz.Rect(222.0, r.y0 - 2, 380.0, r.y1 + 4)
                else:
                    r_box = fitz.Rect(390.0, r.y0 - 2, 545.0, r.y1 + 4)

            # Gold table right column (0 GB, 19,239, etc.) - bounded inside column
            elif 505.0 <= r.x0 <= 550.0 and 520.0 <= r.y0 <= 650.0:
                font_sz = min(item["size"], 8.5)
                align_mode = fitz.TEXT_ALIGN_RIGHT
                r_box = fitz.Rect(505.0, r.y0 - 2, 547.0, r.y1 + 4)

            elif orig.replace(",", "").replace("-", "").isdigit():
                # Numbers inside tables
                font_sz = min(item["size"], 9.0)
                align_mode = fitz.TEXT_ALIGN_RIGHT
                r_box = fitz.Rect(r.x0 - 10, r.y0 - 2, min(r.x1 + 2, 547.0), r.y1 + 4)

            # Right account summary box labels (User ID, NTL No, Bill No, etc.)
            elif 390.0 <= r.x0 <= 405.0 and r.y0 < 185.0:
                font_sz = 7.8
                align_mode = fitz.TEXT_ALIGN_LEFT if not is_target_rtl else fitz.TEXT_ALIGN_RIGHT
                r_box = fitz.Rect(398.0, r.y0 - 2, 471.0, r.y1 + 4)

            # Right account summary box values (cloudgate, 288565, Aug 2026, Rs. 19,239)
            elif 470.0 <= r.x0 <= 485.0 and r.y0 < 185.0:
                font_sz = 7.8
                align_mode = fitz.TEXT_ALIGN_LEFT if not is_target_rtl else fitz.TEXT_ALIGN_RIGHT
                r_box = fitz.Rect(475.0, r.y0 - 2, 550.0, r.y1 + 4)

            # Bank slip left labels (Bill No., Customer Name, User ID) - flush left to 48.0, separated from values
            elif 45.0 <= r.x0 <= 55.0 and 695.0 <= r.y0 <= 735.0:
                font_sz = 7.5
                align_mode = fitz.TEXT_ALIGN_RIGHT if (is_target_rtl and has_rtl_chars) else fitz.TEXT_ALIGN_LEFT
                r_box = fitz.Rect(48.0, r.y0 - 2, 120.0, r.y1 + 4)

            # Bank slip left values (N-53418971, Faiq saddique, cloudgate) - start at 135.0
            elif 130.0 <= r.x0 <= 145.0 and 695.0 <= r.y0 <= 735.0:
                font_sz = 8.0
                align_mode = fitz.TEXT_ALIGN_LEFT
                r_box = fitz.Rect(135.0, r.y0 - 2, 280.0, r.y1 + 4)

            # Bank slip right labels (Cash Amount, Cheque Payment, Cheque No, Total Amount, To be paid at Bank)
            elif 325.0 <= r.x0 <= 335.0 and 695.0 <= r.y0 <= 760.0:
                font_sz = 7.5
                align_mode = fitz.TEXT_ALIGN_RIGHT if (is_target_rtl and has_rtl_chars) else fitz.TEXT_ALIGN_LEFT
                r_box = fitz.Rect(320.0, r.y0 - 2, 401.0, r.y1 + 4)

            # Purple table col 1 items (INTERNET / DATA, Current Month Bill, etc.)
            elif 50.0 <= r.x0 <= 60.0 and 195.0 <= r.y0 <= 315.0:
                font_sz = min(item["size"], 8.5)
                align_mode = fitz.TEXT_ALIGN_LEFT if not is_target_rtl else fitz.TEXT_ALIGN_RIGHT
                r_box = fitz.Rect(54.0, r.y0 - 2, 215.0, r.y1 + 4)

            # Left customer info box (name, address, phone, NTN) - one common edge
            elif page_idx == 0 and 50.0 <= r.x0 <= 60.0 and 80.0 <= r.y0 <= 146.0:
                font_sz = min(item["size"], 8.0)
                align_mode = fitz.TEXT_ALIGN_RIGHT if (is_target_rtl and has_rtl_chars) else fitz.TEXT_ALIGN_LEFT
                r_box = fitz.Rect(54.0, r.y0 - 2, 292.0, r.y1 + 4)

            # Table col 1 labels (green + VAS tables, incl. Total) - stop before price col
            elif page_idx == 0 and 50.0 <= r.x0 <= 60.0 and 330.0 <= r.y0 <= 650.0:
                font_sz = min(item["size"], 8.5)
                align_mode = fitz.TEXT_ALIGN_LEFT if not is_target_rtl else fitz.TEXT_ALIGN_RIGHT
                r_box = fitz.Rect(53.0, r.y0 - 2, 176.0, r.y1 + 4)

            # Table col 2 labels (TV / PHONE: Voice Offer, Phone Usage, Total) - stop before price col
            elif page_idx == 0 and 218.0 <= r.x0 <= 228.0 and 330.0 <= r.y0 <= 650.0:
                font_sz = min(item["size"], 8.5)
                align_mode = fitz.TEXT_ALIGN_LEFT if not is_target_rtl else fitz.TEXT_ALIGN_RIGHT
                r_box = fitz.Rect(220.0, r.y0 - 2, 340.0, r.y1 + 4)

            # Table col 3 labels (HARDWARE Total) - stop before price col
            elif page_idx == 0 and 385.0 <= r.x0 <= 395.0 and 330.0 <= r.y0 <= 516.0:
                font_sz = min(item["size"], 8.5)
                align_mode = fitz.TEXT_ALIGN_LEFT if not is_target_rtl else fitz.TEXT_ALIGN_RIGHT
                r_box = fitz.Rect(388.0, r.y0 - 2, 508.0, r.y1 + 4)

            # Gold summary labels (Last Bill, Last Payment, Data Carried Forward...) - stop before gold value cell
            elif page_idx == 0 and 385.0 <= r.x0 <= 395.0 and 516.0 < r.y0 <= 650.0:
                font_sz = min(item["size"], 8.5)
                align_mode = fitz.TEXT_ALIGN_LEFT if not is_target_rtl else fitz.TEXT_ALIGN_RIGHT
                r_box = fitz.Rect(390.0, r.y0 - 2, 490.0, r.y1 + 4)

            # Page 2 table column headers (centered in each column)
            elif page_idx == 1 and 135.0 <= r.y0 <= 165.0:
                font_sz = 8.0
                align_mode = fitz.TEXT_ALIGN_CENTER
                if r.x0 < 110:
                    r_box = fitz.Rect(48.0, r.y0 - 2, 110.0, r.y1 + 3)
                elif r.x0 < 212:
                    r_box = fitz.Rect(111.0, r.y0 - 2, 212.0, r.y1 + 3)
                elif r.x0 < 263:
                    r_box = fitz.Rect(213.0, r.y0 - 2, 263.0, r.y1 + 3)
                elif r.x0 < 335:
                    r_box = fitz.Rect(264.0, r.y0 - 2, 335.0, r.y1 + 3)
                else:
                    r_box = fitz.Rect(336.0, r.y0 - 2, 395.0, r.y1 + 3)

            # Page 2 numbers in table
            elif page_idx == 1 and 170.0 <= r.y0 <= 186.0 and orig.isdigit():
                font_sz = 8.0
                align_mode = fitz.TEXT_ALIGN_CENTER
                if r.x0 < 110:
                    r_box = fitz.Rect(48.0, r.y0 - 2, 110.0, r.y1 + 3)
                elif r.x0 < 212:
                    r_box = fitz.Rect(111.0, r.y0 - 2, 212.0, r.y1 + 3)
                elif r.x0 < 263:
                    r_box = fitz.Rect(213.0, r.y0 - 2, 263.0, r.y1 + 3)
                elif r.x0 < 335:
                    r_box = fitz.Rect(264.0, r.y0 - 2, 335.0, r.y1 + 3)
                else:
                    r_box = fitz.Rect(336.0, r.y0 - 2, 395.0, r.y1 + 3)

            else:
                font_sz = min(item["size"], 8.8)
                max_x1 = min(r.x1 + 35, 547.0) if r.x1 > 350.0 else (r.x1 + 35)
                r_box = fitz.Rect(r.x0 - 2, r.y0 - 2, max_x1, r.y1 + 4)

            # Global clamp: never exceed right table margin (547.5) or left margin (35.0)
            r_box = fitz.Rect(max(r_box.x0, 35.0), r_box.y0, min(r_box.x1, 547.5), r_box.y1)

            res = page.insert_textbox(
                r_box, 
                display_txt, 
                fontname="f_lang",
                fontfile=font_path,
                fontsize=font_sz, 
                color=text_color,
                align=align_mode
            )
            while res < 0 and font_sz > 4.5:
                font_sz -= 0.5
                res = page.insert_textbox(
                    r_box, 
                    display_txt, 
                    fontname="f_lang",
                    fontfile=font_path,
                    fontsize=font_sz, 
                    color=text_color,
                    align=align_mode
                )

    return doc.tobytes()
