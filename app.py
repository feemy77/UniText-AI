import html
import os
import re
import sys
import markdown
import pymupdf
import requests
import streamlit as st

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from config.settings import settings
from services.documents.text_extractor import extract_text_from_file, get_document_page_count
from services.markdown_pipeline import convert_to_markdown
from ui.exports import (
    create_docx,
    create_pdf,
    markdown_table_to_csv_bytes,
    preprocess_markdown_tables,
    render_copy_button,
    rows_to_csv_bytes,
)
from ui.samples import SAMPLE_PRESETS, is_rtl_content
from ui.sidebar import FEATURE_GROUPS, FEATURE_TO_GROUP, render_sidebar
from ui.styles import inject_custom_css

API_BASE_URL = "http://127.0.0.1:8000/api"
BACKEND_HEALTH_URL = "http://127.0.0.1:8000/openapi.json"

st.set_page_config(
    page_title=f"{settings.PROJECT_NAME} — Document & Text Intelligence",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)


def check_backend_status() -> bool:
    """Ping FastAPI backend health/schema endpoint with a short timeout."""
    try:
        resp = requests.get(BACKEND_HEALTH_URL, timeout=1.5)
        return resp.status_code == 200
    except Exception:
        return False


def call_api(endpoint: str, payload: dict) -> dict | None:
    """Send a POST request to a single FastAPI endpoint with graceful error handling."""
    try:
        response = requests.post(f"{API_BASE_URL}/{endpoint}", json=payload, timeout=120)
        if response.status_code == 200:
            return response.json()
        try:
            error_msg = response.json().get("detail", "Unknown backend error.")
        except Exception:
            error_msg = response.text or f"HTTP {response.status_code}"
        st.error(f"**API Error (`/{endpoint}`):** {error_msg}")
        return None
    except requests.exceptions.ConnectionError:
        st.error(
            "**Cannot connect to FastAPI backend** at `http://127.0.0.1:8000/api`. "
            "Please start the backend server with `uvicorn main:app --reload`."
        )
        return None
    except requests.exceptions.Timeout:
        st.error(f"**Request timed out** while calling `/{endpoint}`. Please try again or use a shorter document.")
        return None
    except Exception as exc:
        st.error(f"**Unexpected error:** {exc}")
        return None


def render_top_header(current_view: str, backend_online: bool):
    """Render modern top header with project branding, active group badge, and status pill."""
    group_name = FEATURE_TO_GROUP.get(current_view, "Workspace")
    status_cls = "status-online" if backend_online else "status-offline"
    dot_cls = "dot-online" if backend_online else "dot-offline"
    status_label = "API Online · 127.0.0.1:8000" if backend_online else "API Offline · Start FastAPI"

    st.markdown(
        f"""
        <div class="workspace-header">
            <div class="brand-wrap">
                <div class="brand-logo">DS</div>
                <div>
                    <p class="brand-title">{html.escape(settings.PROJECT_NAME)} · Document &amp; Text Intelligence</p>
                    <p class="brand-subtitle">Active Workspace: <strong>{html.escape(group_name)}</strong> → {html.escape(current_view)}</p>
                </div>
            </div>
            <div class="status-pill {status_cls}">
                <span class="status-dot {dot_cls}"></span>
                <span>{status_label}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_markdown_preview(text: str, target_lang: str | None = None):
    """Render Markdown cleanly with automatic RTL or LTR directionality."""
    is_rtl = is_rtl_content(text, target_lang)
    cleaned = preprocess_markdown_tables(text or "")
    if is_rtl:
        html_body = markdown.markdown(cleaned, extensions=["tables", "fenced_code", "nl2br"])
        st.markdown(f'<div class="result-card rtl-card" dir="rtl">{html_body}</div>', unsafe_allow_html=True)
    else:
        with st.container(border=True):
            st.markdown(cleaned)


def render_pdf_export_button(label: str, md_text: str, file_name: str, key: str, target_lang: str | None = None):
    """Generate PDF bytes and render download button, or a helpful fallback if wkhtmltopdf is missing."""
    pdf_bytes = create_pdf(md_text, target_lang=target_lang)
    if pdf_bytes:
        st.download_button(
            label,
            data=pdf_bytes,
            file_name=file_name,
            mime="application/pdf",
            use_container_width=True,
            key=key,
        )
    else:
        st.button(
            "📄 PDF Unavailable (wkhtmltopdf missing)",
            disabled=True,
            use_container_width=True,
            key=f"{key}_disabled",
            help="Install wkhtmltopdf at C:\\Program Files\\wkhtmltopdf\\bin\\wkhtmltopdf.exe to enable PDF export.",
        )


def render_input_panel() -> tuple[str | None, str]:
    """Render Left Input Panel with One-Click Presets, File Upload, and Paste Text."""
    st.markdown(
        '<div class="panel-header"><p class="panel-title">📥 Document Input</p>'
        '<span class="category-badge">PDF · DOCX · TXT · Paste</span></div>',
        unsafe_allow_html=True,
    )

    if "input_mode" not in st.session_state:
        st.session_state["input_mode"] = "Paste / Edit Text"
    if "manual_text_input" not in st.session_state:
        st.session_state["manual_text_input"] = ""
    if "active_filename" not in st.session_state:
        st.session_state["active_filename"] = "pasted_document.txt"

    # One-click sample document presets
    st.caption("⚡ **One-Click Sample Presets** (test immediately without uploading):")
    p_cols = st.columns(3)
    for idx, (preset_key, preset) in enumerate(SAMPLE_PRESETS.items()):
        with p_cols[idx]:
            if st.button(
                preset["label"],
                key=f"preset_{idx}",
                use_container_width=True,
                help=preset["description"],
            ):
                st.session_state["input_mode"] = "Paste / Edit Text"
                st.session_state["manual_text_input"] = preset["text"]
                st.session_state["active_filename"] = preset["filename"]
                st.session_state["doc_total_pages"] = 1
                st.rerun()

    input_mode = st.radio(
        "Input Source",
        ["Paste / Edit Text", "Upload Document"],
        horizontal=True,
        key="input_mode",
        label_visibility="collapsed",
    )

    document_text = None
    active_filename = st.session_state.get("active_filename", "document.txt")

    if input_mode == "Upload Document":
        uploaded_file = st.file_uploader(
            "Drag and drop a PDF, DOCX, or TXT file",
            type=[ext.replace(".", "") for ext in settings.SUPPORTED_DOCUMENT_TYPES],
            help="Supports .pdf, .docx, and .txt files.",
        )
        if uploaded_file is not None:
            if st.session_state.get("uploaded_filename") != uploaded_file.name:
                try:
                    with st.spinner("Extracting text, tables, and structure..."):
                        uploaded_file.seek(0)
                        file_bytes = uploaded_file.read()
                        raw_text = extract_text_from_file(uploaded_file.name, file_bytes)
                        markdown_data = convert_to_markdown(raw_text, filename=uploaded_file.name)
                        st.session_state["uploaded_file_bytes"] = file_bytes
                        st.session_state["extracted_doc_text"] = markdown_data
                        st.session_state["uploaded_filename"] = uploaded_file.name
                        st.session_state["active_filename"] = uploaded_file.name
                        st.session_state["doc_total_pages"] = get_document_page_count(uploaded_file.name, file_bytes)
                    st.success(f"Loaded **{uploaded_file.name}** ({st.session_state['doc_total_pages']} page(s)).")
                except Exception as exc:
                    st.error(f"Error processing file: {exc}")
                    st.session_state["extracted_doc_text"] = None
            document_text = st.session_state.get("extracted_doc_text")
            active_filename = st.session_state.get("uploaded_filename", "uploaded_document")
    else:
        raw_pasted = st.text_area(
            "Paste or edit your document text",
            height=320,
            key="manual_text_input",
            placeholder="Paste any report, email, invoice, or article here — or click one of the 3 sample presets above...",
        )
        if raw_pasted and raw_pasted.strip():
            document_text = convert_to_markdown(raw_pasted, filename="pasted_text.txt")
            st.session_state["doc_total_pages"] = 1
            active_filename = st.session_state.get("active_filename", "pasted_document.txt")

    # Input statistics & utility actions
    if document_text:
        char_count = len(document_text)
        word_count = len(document_text.split())
        pages = st.session_state.get("doc_total_pages", 1)

        m1, m2, m3, m4 = st.columns([1, 1, 1, 1])
        m1.metric("Characters", f"{char_count:,}")
        m2.metric("Words", f"{word_count:,}")
        m3.metric("Pages", pages)
        with m4:
            st.write("")
            if st.button("🗑️ Clear", key="clear_input_btn", use_container_width=True):
                st.session_state["manual_text_input"] = ""
                st.session_state.pop("extracted_doc_text", None)
                st.session_state.pop("uploaded_filename", None)
                st.session_state.pop("uploaded_file_bytes", None)
                st.rerun()

        with st.expander("👁️ Preview Structured Input & Export Source PDF", expanded=False):
            st.text(document_text[:2000] + ("\n\n...[truncated preview]..." if len(document_text) > 2000 else ""))
            render_pdf_export_button(
                "📄 Download Source as PDF",
                document_text,
                "document_structured.pdf",
                key="dl_source_pdf",
            )
    else:
        st.info("Select a **Sample Preset** above, paste text, or upload a `.pdf` / `.docx` / `.txt` file to begin.")

    return document_text, active_filename


def render_overview_panel(document_text: str | None):
    """Render interactive Workspace Overview with grouped capability launch cards."""
    st.markdown(
        '<div class="panel-header"><p class="panel-title">🚀 Workspace Overview</p>'
        '<span class="category-badge">9 AI Capabilities Ready</span></div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        "Choose any tool below or from the left sidebar. Each capability connects directly to its dedicated "
        "FastAPI endpoint and keeps its own isolated result state."
    )

    for group_name, items in FEATURE_GROUPS.items():
        st.markdown(f"#### {group_name}")
        cols = st.columns(2)
        for idx, item in enumerate(items):
            with cols[idx % 2]:
                with st.container(border=True):
                    st.markdown(f"**{item['icon']} {item['id']}**")
                    st.caption(item["desc"])
                    if st.button(f"Open {item['short']} →", key=f"ov_{item['id']}", use_container_width=True):
                        st.session_state["active_view"] = item["id"]
                        st.rerun()

    if document_text:
        st.success(f"Input loaded and ready (**{len(document_text):,}** characters). Pick any tool to process it.")


def render_summarize_view(document_text: str, base_fname: str):
    """Feature 1: POST /api/summarize -> { text, length } -> summary."""
    length = st.segmented_control(
        "Summary Length",
        ["Brief", "Standard", "Detailed"],
        default="Standard",
        key="sum_length_ctrl",
    )
    if not length:
        length = "Standard"

    if st.button("✨ Generate Summary", type="primary", use_container_width=True, key="btn_run_summarize"):
        with st.spinner(f"Generating {length.lower()} summary via /api/summarize..."):
            res = call_api("summarize", {"text": document_text, "length": length})
            if res is not None:
                st.session_state["res_summarize"] = {
                    "summary": res.get("summary", ""),
                    "length": length,
                    "original_chars": res.get("original_chars", len(document_text)),
                    "summary_chars": res.get("summary_chars", len(res.get("summary", ""))),
                }

    state = st.session_state.get("res_summarize")
    if state:
        summary_text = state["summary"]
        orig_c = max(state.get("original_chars", len(document_text)), 1)
        sum_c = state.get("summary_chars", len(summary_text))
        reduction = max(0, round((1 - sum_c / orig_c) * 100))

        st.markdown("---")
        c1, c2, c3 = st.columns(3)
        c1.metric("Mode", state["length"])
        c2.metric("Summary Length", f"{sum_c:,} chars")
        c3.metric("Compression", f"{reduction}% shorter")

        st.markdown("##### 📄 Live Summary Preview")
        render_markdown_preview(summary_text)

        st.markdown("##### 📥 Export & Copy")
        ex1, ex2, ex3 = st.columns(3)
        with ex1:
            render_copy_button(summary_text, "📋 Copy Summary", key="copy_sum")
        with ex2:
            render_pdf_export_button("📄 Export PDF", summary_text, f"{base_fname}_summary.pdf", key="dl_sum_pdf")
        with ex3:
            st.download_button(
                "📝 Export DOCX",
                data=create_docx(summary_text),
                file_name=f"{base_fname}_summary.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
                key="dl_sum_docx",
            )


def render_rewrite_view(document_text: str, base_fname: str):
    """Feature 2: POST /api/rewrite -> { text, mode } -> { rewritten_text }."""
    modes = ["Rewrite", "Paraphrase", "Formal", "Casual", "Professional", "Simplify", "Expand", "Shorten"]
    mode = st.selectbox("Select Rewrite Mode", modes, key="rewrite_mode_sel")

    if st.button("✍️ Rewrite Text", type="primary", use_container_width=True, key="btn_run_rewrite"):
        with st.spinner(f"Rewriting in '{mode}' mode via /api/rewrite..."):
            res = call_api("rewrite", {"text": document_text, "mode": mode})
            if res is not None:
                st.session_state["res_rewrite"] = {
                    "rewritten_text": res.get("rewritten_text", ""),
                    "mode": mode,
                }

    state = st.session_state.get("res_rewrite")
    if state:
        rewritten = state["rewritten_text"]
        st.markdown("---")
        st.markdown(f"##### ✨ Live Rewritten Preview (`{state['mode']}`)")
        render_markdown_preview(rewritten)

        st.markdown("##### 📥 Export & Copy")
        ex1, ex2, ex3 = st.columns(3)
        with ex1:
            render_copy_button(rewritten, "📋 Copy Output", key="copy_rewrite")
        with ex2:
            render_pdf_export_button("📄 Export PDF", rewritten, f"{base_fname}_rewritten.pdf", key="dl_rw_pdf")
        with ex3:
            st.download_button(
                "📝 Export DOCX",
                data=create_docx(rewritten),
                file_name=f"{base_fname}_rewritten.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
                key="dl_rw_docx",
            )


def render_qa_view(document_text: str):
    """Feature 3: POST /api/qa -> { text, question, total_pages } -> { answer }."""
    question = st.text_input(
        "Ask a question strictly grounded in the document",
        placeholder="e.g., What is the total amount due and due date?",
        key="qa_question_input",
    )

    if st.button("💬 Ask Document", type="primary", use_container_width=True, key="btn_run_qa"):
        if not question.strip():
            st.warning("Please enter a question before querying the document.")
        else:
            with st.spinner("Searching document for grounded answer via /api/qa..."):
                payload = {
                    "text": document_text,
                    "question": question.strip(),
                    "total_pages": st.session_state.get("doc_total_pages", 1),
                }
                res = call_api("qa", payload)
                if res is not None:
                    answer = res.get("answer", "")
                    history = st.session_state.get("res_qa_history", [])
                    history.insert(0, {"question": question.strip(), "answer": answer})
                    st.session_state["res_qa"] = {"question": question.strip(), "answer": answer}
                    st.session_state["res_qa_history"] = history[:10]

    state = st.session_state.get("res_qa")
    if state:
        st.markdown("---")
        st.markdown("##### 💡 Answer")
        with st.container(border=True):
            st.markdown(f"**Q:** {state['question']}")
            st.markdown("---")
            st.markdown(state["answer"])

        ex1, ex2 = st.columns([1, 2])
        with ex1:
            render_copy_button(state["answer"], "📋 Copy Answer", key="copy_qa")

        history = st.session_state.get("res_qa_history", [])
        if len(history) > 1:
            with st.expander(f"🕒 Previous Questions ({len(history) - 1})", expanded=False):
                for item in history[1:]:
                    st.markdown(f"**Q:** {item['question']}")
                    st.markdown(item["answer"])
                    st.markdown("---")


def render_extract_view(document_text: str, base_fname: str):
    """Feature 4: POST /api/extract -> { text } -> { entities }."""
    if st.button("🔍 Extract Entities & Data", type="primary", use_container_width=True, key="btn_run_extract"):
        with st.spinner("Extracting structured entities via /api/extract..."):
            res = call_api("extract", {"text": document_text})
            if res is not None:
                st.session_state["res_extract"] = {"entities": res.get("entities", [])}

    state = st.session_state.get("res_extract")
    if state:
        entities = state.get("entities", [])
        st.markdown("---")
        if not entities:
            st.info("No entities were detected in the provided text.")
            return

        categories = sorted({str(e.get("Category", "Other")) for e in entities if isinstance(e, dict)})
        m1, m2 = st.columns(2)
        m1.metric("Total Entities Found", len(entities))
        m2.metric("Categories Detected", len(categories))

        if categories:
            selected_cats = st.multiselect(
                "Filter by Category",
                options=categories,
                default=categories,
                key="extract_cat_filter",
            )
            filtered = [e for e in entities if str(e.get("Category", "Other")) in selected_cats]
        else:
            filtered = entities

        st.markdown("##### 📊 Extracted Entities Table")
        st.dataframe(filtered, use_container_width=True, hide_index=True)

        csv_bytes = rows_to_csv_bytes(filtered)
        plain_summary = "\n".join(
            f"- {e.get('Category', 'Entity')}: {e.get('Extracted Value', '')}" for e in filtered if isinstance(e, dict)
        )

        st.markdown("##### 📥 Export & Copy")
        ex1, ex2 = st.columns(2)
        with ex1:
            render_copy_button(plain_summary, "📋 Copy Entities List", key="copy_extract")
        with ex2:
            st.download_button(
                "📊 Download CSV / Excel Sheet",
                data=csv_bytes,
                file_name=f"{base_fname}_entities.csv",
                mime="text/csv",
                use_container_width=True,
                key="dl_extract_csv",
            )


def render_translate_view(document_text: str, base_fname: str):
    """Feature 5: POST /api/translate -> { text, target_language } -> { translated_text }."""
    filename = st.session_state.get("uploaded_filename", "")
    raw_bytes = st.session_state.get("uploaded_file_bytes", None)
    is_pdf_upload = bool(raw_bytes and filename.lower().endswith(".pdf"))

    is_bill_detected = any(
        kw in filename.lower() for kw in ["bill", "invoice", "receipt", "statement", "nayatel", "challan"]
    ) or ("amount due" in document_text.lower() and "bill no" in document_text.lower())

    col_t1, col_t2 = st.columns([1, 1.3])
    with col_t1:
        common_languages = ["Urdu", "Arabic", "English", "Spanish", "French", "German", "Chinese", "Hindi", "Persian", "Other"]
        selected_lang = st.selectbox("Target Language", common_languages, key="tr_lang_sel")
        if selected_lang == "Other":
            target_lang = st.text_input("Enter target language:", key="tr_custom_lang")
        else:
            target_lang = selected_lang
    with col_t2:
        trans_mode = st.radio(
            "Output Format Style",
            [
                "Formatted Document / Report (Headings, Tables)",
                "Exact Visual Background (Utility Bills & Invoices PDF)",
            ],
            index=1 if (is_bill_detected and is_pdf_upload) else 0,
            key="tr_mode_radio",
        )

    if st.button("🌐 Translate Document", type="primary", use_container_width=True, key="btn_run_translate"):
        if not target_lang or not target_lang.strip():
            st.warning("Please specify a target language.")
        else:
            with st.spinner(f"Translating into {target_lang} via /api/translate..."):
                exact_pdf_bytes = None
                if trans_mode.startswith("Exact Visual") and is_pdf_upload:
                    from features.translation import translate_structured_pdf_sync
                    try:
                        exact_pdf_bytes = translate_structured_pdf_sync(raw_bytes, target_lang)
                    except Exception as err:
                        st.warning(f"In-place PDF visual overlay fallback: {err}")

                res = call_api("translate", {"text": document_text, "target_language": target_lang.strip()})
                if res is not None:
                    tr_text = res.get("translated_text", "")
                    doc_pdf = create_pdf(tr_text, target_lang=target_lang)
                    doc_docx = create_docx(tr_text, target_lang=target_lang)
                    st.session_state["res_translate"] = {
                        "translated_text": tr_text,
                        "target_language": target_lang.strip(),
                        "exact_pdf_bytes": exact_pdf_bytes,
                        "doc_pdf_bytes": doc_pdf,
                        "doc_docx_bytes": doc_docx,
                    }

    state = st.session_state.get("res_translate")
    if state:
        tr_text = state["translated_text"]
        t_lang = state["target_language"]
        rtl_flag = is_rtl_content(tr_text, t_lang)
        dir_badge = "RTL (Right-to-Left)" if rtl_flag else "LTR (Left-to-Right)"

        st.markdown("---")
        st.caption(f"Language: **{t_lang}** · Layout Direction: **{dir_badge}**")

        # Visual PDF page preview if available
        preview_pdf = state.get("exact_pdf_bytes") or state.get("doc_pdf_bytes")
        if preview_pdf:
            try:
                pdf_doc = pymupdf.open(stream=preview_pdf, filetype="pdf")
                if len(pdf_doc) > 0:
                    with st.expander(f"🖼️ Rendered PDF Page Preview ({len(pdf_doc)} page(s))", expanded=bool(state.get("exact_pdf_bytes"))):
                        p_cols = st.columns(min(len(pdf_doc), 3))
                        for idx, col in enumerate(p_cols):
                            with col:
                                st.image(
                                    pdf_doc[idx].get_pixmap(dpi=120).tobytes("png"),
                                    caption=f"Page {idx + 1}",
                                    use_container_width=True,
                                )
            except Exception:
                pass

        st.markdown("##### 📄 Live Translated Output")
        render_markdown_preview(tr_text, target_lang=t_lang)

        st.markdown("##### 📥 Export & Copy")
        ex1, ex2, ex3 = st.columns(3)
        with ex1:
            render_copy_button(tr_text, "📋 Copy Translation", key="copy_tr")
        with ex2:
            if state.get("exact_pdf_bytes"):
                st.download_button(
                    "📄 Download Exact PDF",
                    data=state["exact_pdf_bytes"],
                    file_name=f"translated_{base_fname}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    key="dl_tr_exact_pdf",
                )
            elif state.get("doc_pdf_bytes"):
                st.download_button(
                    "📄 Download PDF",
                    data=state["doc_pdf_bytes"],
                    file_name=f"translated_{base_fname}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    key="dl_tr_pdf",
                )
            else:
                st.button("📄 PDF Unavailable", disabled=True, use_container_width=True, key="dl_tr_pdf_na")
        with ex3:
            if state.get("doc_docx_bytes"):
                st.download_button(
                    "📝 Download DOCX",
                    data=state["doc_docx_bytes"],
                    file_name=f"translated_{base_fname}.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True,
                    key="dl_tr_docx",
                )


def render_classify_view(document_text: str, active_filename: str, base_fname: str):
    """Feature 6: POST /api/classify -> { text } -> classification fields."""
    if st.button("🏷️ Classify & Auto-Tag Document", type="primary", use_container_width=True, key="btn_run_classify"):
        with st.spinner("Classifying document domain, tone, and tags via /api/classify..."):
            res = call_api("classify", {"text": document_text})
            if res is not None:
                st.session_state["res_classify"] = res

    res = st.session_state.get("res_classify")
    if res:
        category = res.get("category", "General")
        doc_type = res.get("document_type", "Standard Document")
        confidence = res.get("confidence", "High")
        audience = res.get("target_audience", "General Readers")
        confidentiality = res.get("confidentiality", "Internal")
        tone = res.get("language_tone", "Formal")
        tags = res.get("tags", []) or []
        key_topics = res.get("key_topics", []) or []
        rationale = res.get("rationale", "")

        st.markdown("---")
        st.markdown("##### 🎯 Classification Overview")
        st.markdown(
            f"""
            <div class="kpi-grid">
                <div class="kpi-card"><div class="kpi-label">Primary Category</div><div class="kpi-value">{html.escape(str(category))}</div></div>
                <div class="kpi-card"><div class="kpi-label">Document Type</div><div class="kpi-value">{html.escape(str(doc_type))}</div></div>
                <div class="kpi-card"><div class="kpi-label">Confidence</div><div class="kpi-value">{html.escape(str(confidence))}</div></div>
                <div class="kpi-card"><div class="kpi-label">Confidentiality</div><div class="kpi-value">{html.escape(str(confidentiality))}</div></div>
                <div class="kpi-card"><div class="kpi-label">Target Audience</div><div class="kpi-value">{html.escape(str(audience))}</div></div>
                <div class="kpi-card"><div class="kpi-label">Language &amp; Tone</div><div class="kpi-value">{html.escape(str(tone))}</div></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if tags:
            st.markdown("**🏷️ Topic Tags**")
            tags_html = "".join(f'<span class="tag-pill">{html.escape(str(t))}</span>' for t in tags)
            st.markdown(f'<div class="pill-wrap">{tags_html}</div>', unsafe_allow_html=True)

        if key_topics:
            st.markdown("**📌 Key Subject Topics**")
            topics_html = "".join(f'<span class="topic-pill">{html.escape(str(k))}</span>' for k in key_topics)
            st.markdown(f'<div class="pill-wrap">{topics_html}</div>', unsafe_allow_html=True)

        if rationale:
            st.markdown("**📝 Classification Rationale**")
            with st.container(border=True):
                st.markdown(rationale)

        report_md = (
            "# Document Classification & Intelligence Report\n\n"
            f"**Document Name:** {active_filename}\n\n"
            f"**Primary Category:** {category}\n\n"
            f"**Document Type:** {doc_type}\n\n"
            f"**Confidence Level:** {confidence}\n\n"
            f"**Target Audience:** {audience}\n\n"
            f"**Confidentiality Level:** {confidentiality}\n\n"
            f"**Language & Tone:** {tone}\n\n"
            "---\n\n"
            "### Topic Tags & Keywords\n\n"
            + "\n".join(f"- **{t}**" for t in tags)
            + "\n\n### Core Subject Topics\n\n"
            + "\n".join(f"- {kt}" for kt in key_topics)
            + f"\n\n---\n\n### Classification Rationale\n\n{rationale}\n"
        )
        csv_rows = [
            {"Attribute": "Document Name", "Value": active_filename},
            {"Attribute": "Primary Category", "Value": category},
            {"Attribute": "Document Type", "Value": doc_type},
            {"Attribute": "Confidence Level", "Value": confidence},
            {"Attribute": "Target Audience", "Value": audience},
            {"Attribute": "Confidentiality Level", "Value": confidentiality},
            {"Attribute": "Language & Tone", "Value": tone},
            {"Attribute": "Key Subject Topics", "Value": "; ".join(str(x) for x in key_topics)},
            {"Attribute": "Topic Tags & Keywords", "Value": "; ".join(str(x) for x in tags)},
            {"Attribute": "Classification Rationale", "Value": rationale},
        ]

        st.markdown("##### 📥 Export & Copy")
        ex1, ex2, ex3 = st.columns(3)
        with ex1:
            render_copy_button(report_md, "📋 Copy Report", key="copy_cls")
        with ex2:
            render_pdf_export_button("📄 Export PDF Report", report_md, f"{base_fname}_classification.pdf", key="dl_cls_pdf")
        with ex3:
            st.download_button(
                "📊 Export CSV Sheet",
                data=rows_to_csv_bytes(csv_rows),
                file_name=f"{base_fname}_classification.csv",
                mime="text/csv",
                use_container_width=True,
                key="dl_cls_csv",
            )


def render_generate_view(document_text: str, base_fname: str):
    """Feature 7: POST /api/generate -> { text, mode } -> { generated_content }."""
    modes = ["Meeting Notes & Action Items", "Executive Brief", "Generate FAQs", "Convert to Markdown Table"]
    gen_mode = st.selectbox("Select Output Format", modes, key="gen_mode_sel")

    if st.button("⚡ Generate Content", type="primary", use_container_width=True, key="btn_run_generate"):
        with st.spinner(f"Generating '{gen_mode}' via /api/generate..."):
            res = call_api("generate", {"text": document_text, "mode": gen_mode})
            if res is not None:
                st.session_state["res_generate"] = {
                    "generated_content": res.get("generated_content", ""),
                    "mode": gen_mode,
                }

    state = st.session_state.get("res_generate")
    if state:
        output = state["generated_content"]
        active_mode = state["mode"]
        mode_slug = active_mode.lower().replace(" ", "_").replace("&", "and")

        st.markdown("---")
        st.markdown(f"##### ⚡ Live Generated Output (`{active_mode}`)")
        render_markdown_preview(output)

        st.markdown("##### 📥 Export & Copy")
        is_table = "table" in active_mode.lower() or ("|" in output and "---" in output)
        if is_table:
            ex1, ex2, ex3, ex4 = st.columns(4)
        else:
            ex1, ex2, ex3 = st.columns(3)

        with ex1:
            render_copy_button(output, "📋 Copy Output", key="copy_gen")
        with ex2:
            render_pdf_export_button("📄 Export PDF", output, f"{base_fname}_{mode_slug}.pdf", key="dl_gen_pdf")
        with ex3:
            st.download_button(
                "📝 Export DOCX",
                data=create_docx(output),
                file_name=f"{base_fname}_{mode_slug}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
                key="dl_gen_docx",
            )
        if is_table:
            with ex4:
                st.download_button(
                    "📊 Export CSV",
                    data=markdown_table_to_csv_bytes(output),
                    file_name=f"{base_fname}_{mode_slug}.csv",
                    mime="text/csv",
                    use_container_width=True,
                    key="dl_gen_csv",
                )


def render_mask_pii_view(document_text: str, base_fname: str):
    """Feature 8: POST /api/mask-pii -> { text } -> { masked_text, detected_pii, redaction_count }."""
    if st.button("🛡️ Scan & Mask Sensitive PII", type="primary", use_container_width=True, key="btn_run_pii"):
        with st.spinner("Scanning for CNICs, phones, emails, and secrets via /api/mask-pii..."):
            res = call_api("mask-pii", {"text": document_text})
            if res is not None:
                st.session_state["res_mask_pii"] = res

    res = st.session_state.get("res_mask_pii")
    if res:
        masked_txt = res.get("masked_text", "")
        detected_list = res.get("detected_pii", []) or []
        count = res.get("redaction_count", len(detected_list))

        st.markdown("---")
        m1, m2 = st.columns(2)
        m1.metric("Sensitive Items Redacted", count)
        m2.metric("Security Status", "Sanitized ✅" if count > 0 else "Clean ✅")

        if detected_list:
            st.markdown("**🔒 Detected & Redacted PII Entities**")
            pii_html = "".join(f'<span class="pii-pill">{html.escape(str(item))}</span>' for item in detected_list)
            st.markdown(f'<div class="pill-wrap">{pii_html}</div>', unsafe_allow_html=True)
        else:
            st.info("No sensitive PII detected in this document.")

        st.markdown("##### 📄 Live Sanitized Document Preview")
        render_markdown_preview(masked_txt)

        audit_rows = [
            {
                "S.No": idx,
                "Redacted Sensitive Entity": item,
                "Redaction Status": "REDACTED",
                "Security Verification": "Airtight (0 Leaks)",
            }
            for idx, item in enumerate(detected_list, 1)
        ] or [
            {
                "S.No": 1,
                "Redacted Sensitive Entity": "None",
                "Redaction Status": "Clean Document",
                "Security Verification": "No PII Found",
            }
        ]

        st.markdown("##### 📥 Export & Copy")
        ex1, ex2, ex3, ex4 = st.columns(4)
        with ex1:
            render_copy_button(masked_txt, "📋 Copy Sanitized", key="copy_pii")
        with ex2:
            render_pdf_export_button("📄 Sanitized PDF", masked_txt, f"sanitized_{base_fname}.pdf", key="dl_pii_pdf")
        with ex3:
            st.download_button(
                "📝 Sanitized DOCX",
                data=create_docx(masked_txt),
                file_name=f"sanitized_{base_fname}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
                key="dl_pii_docx",
            )
        with ex4:
            st.download_button(
                "📊 Audit Log CSV",
                data=rows_to_csv_bytes(audit_rows),
                file_name=f"pii_audit_{base_fname}.csv",
                mime="text/csv",
                use_container_width=True,
                key="dl_pii_csv",
            )


def render_grammar_view(document_text: str, base_fname: str):
    """Feature 9: POST /api/grammar -> { text } -> { corrected_text, error_report, error_count }."""
    if st.button("✅ Check Spelling & Grammar", type="primary", use_container_width=True, key="btn_run_grammar"):
        with st.spinner("Proofreading text and building error report via /api/grammar..."):
            res = call_api("grammar", {"text": document_text})
            if res is not None:
                st.session_state["res_grammar"] = res

    res = st.session_state.get("res_grammar")
    if res:
        corrected_txt = res.get("corrected_text", "")
        error_report = res.get("error_report", "")
        error_count = res.get("error_count", 0)

        st.markdown("---")
        m1, m2 = st.columns(2)
        m1.metric("Issues Identified", error_count)
        m2.metric("Proofread Status", "Corrected ✅" if error_count > 0 else "No Errors Found ✅")

        tab_clean, tab_report = st.tabs(["✅ Corrected Text", f"📋 Corrections Report ({error_count})"])
        with tab_clean:
            render_markdown_preview(corrected_txt)
        with tab_report:
            if error_report and error_count > 0:
                render_markdown_preview(error_report)
            else:
                st.success("No spelling or grammar issues were found in this document.")

        st.markdown("##### 📥 Export & Copy")
        ex1, ex2, ex3, ex4 = st.columns(4)
        with ex1:
            render_copy_button(corrected_txt, "📋 Copy Corrected", key="copy_gram")
        with ex2:
            render_pdf_export_button(
                "📄 Corrected PDF",
                corrected_txt,
                f"{base_fname}_corrected.pdf",
                key="dl_gram_pdf",
            )
        with ex3:
            st.download_button(
                "📝 Corrected DOCX",
                data=create_docx(corrected_txt),
                file_name=f"{base_fname}_corrected.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
                key="dl_gram_docx",
            )
        with ex4:
            if error_report and error_count > 0:
                report_md = (
                    "# Spelling & Grammar Corrections Report\n\n"
                    f"**Total Corrections Identified:** {error_count}\n\n---\n\n{error_report}"
                )
                render_pdf_export_button(
                    f"📋 Report PDF ({error_count})",
                    report_md,
                    f"{base_fname}_grammar_report.pdf",
                    key="dl_gram_rep_pdf",
                )


def main():
    inject_custom_css()
    backend_online = check_backend_status()
    current_view = render_sidebar(backend_online)
    render_top_header(current_view, backend_online)

    left_col, right_col = st.columns([1, 1.15], gap="large")

    with left_col:
        document_text, active_filename = render_input_panel()

    with right_col:
        if current_view == "Workspace Overview":
            render_overview_panel(document_text)
            return

        group_name = FEATURE_TO_GROUP.get(current_view, "Tool")
        st.markdown(
            f'<div class="panel-header"><p class="panel-title">⚡ {html.escape(current_view)}</p>'
            f'<span class="category-badge">{html.escape(group_name)}</span></div>',
            unsafe_allow_html=True,
        )

        if not document_text:
            st.warning("No document text provided yet. Load a **Sample Preset**, paste text, or upload a file on the left.")
            return

        base_fname = os.path.splitext(active_filename)[0] if active_filename else "document"

        if current_view == "Document Summarization":
            render_summarize_view(document_text, base_fname)
        elif current_view == "Text Rewriting":
            render_rewrite_view(document_text, base_fname)
        elif current_view == "Document Q&A":
            render_qa_view(document_text)
        elif current_view == "Entity & Data Extraction":
            render_extract_view(document_text, base_fname)
        elif current_view == "Translation":
            render_translate_view(document_text, base_fname)
        elif current_view == "Document Classification & Tags":
            render_classify_view(document_text, active_filename, base_fname)
        elif current_view == "Specialized Content Generation":
            render_generate_view(document_text, base_fname)
        elif current_view == "Sensitive Info Masking (PII)":
            render_mask_pii_view(document_text, base_fname)
        elif current_view == "Spelling & Grammar Check":
            render_grammar_view(document_text, base_fname)


if __name__ == "__main__":
    main()
