import streamlit as st

FEATURE_GROUPS = {
    "Transform": [
        {"id": "Document Summarization", "icon": "📝", "short": "Summarize", "desc": "Brief, Standard, or Detailed executive summaries."},
        {"id": "Text Rewriting", "icon": "✍️", "short": "Rewrite & Tone", "desc": "Paraphrase, Formal, Casual, Simplify, Expand, or Shorten."},
        {"id": "Translation", "icon": "🌐", "short": "Translate (RTL/LTR)", "desc": "Multi-language translation with Urdu/Arabic RTL support."},
        {"id": "Specialized Content Generation", "icon": "⚡", "short": "Generate Content", "desc": "Meeting Notes, Executive Briefs, FAQs, or Markdown Tables."},
    ],
    "Analyze & Extract": [
        {"id": "Document Q&A", "icon": "💬", "short": "Document Q&A", "desc": "Grounded question answering with page citations."},
        {"id": "Entity & Data Extraction", "icon": "🔍", "short": "Extract Entities", "desc": "People, organizations, dates, amounts, and contacts."},
        {"id": "Document Classification & Tags", "icon": "🏷️", "short": "Classify & Tag", "desc": "Category, domain, confidentiality, tags, and rationale."},
    ],
    "Protect & Polish": [
        {"id": "Sensitive Info Masking (PII)", "icon": "🛡️", "short": "Mask PII", "desc": "Detect and redact CNIC, emails, phones, and passwords."},
        {"id": "Spelling & Grammar Check", "icon": "✅", "short": "Grammar Check", "desc": "Fix spelling & grammar with a detailed error report."},
    ],
}

FEATURE_TO_GROUP = {
    item["id"]: group
    for group, items in FEATURE_GROUPS.items()
    for item in items
}


def render_sidebar(backend_online: bool) -> str:
    """Render grouped navigation sidebar and return the active view name."""
    if "active_view" not in st.session_state:
        st.session_state["active_view"] = "Workspace Overview"

    current = st.session_state["active_view"]

    with st.sidebar:
        st.markdown("### 🧠 DocSmart AI")
        st.caption("AI Document & Text Intelligence")

        if st.button(
            "🏠 Workspace Overview",
            key="nav_overview",
            use_container_width=True,
            type="primary" if current == "Workspace Overview" else "secondary",
        ):
            st.session_state["active_view"] = "Workspace Overview"
            st.rerun()

        for group_name, items in FEATURE_GROUPS.items():
            st.markdown(f'<div class="nav-group-label">{group_name}</div>', unsafe_allow_html=True)
            for item in items:
                is_active = current == item["id"]
                if st.button(
                    f"{item['icon']} {item['short']}",
                    key=f"nav_{item['id']}",
                    use_container_width=True,
                    type="primary" if is_active else "secondary",
                ):
                    st.session_state["active_view"] = item["id"]
                    st.rerun()

        st.markdown("---")
        status_text = "FastAPI Connected ✅" if backend_online else "FastAPI Offline ❌"
        st.markdown(f"**API Status:** {status_text}")
        st.caption("Endpoint: `http://127.0.0.1:8000/api`")

    return st.session_state["active_view"]
