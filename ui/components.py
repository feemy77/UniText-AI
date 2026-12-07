import streamlit as st
from config.settings import settings
from utils.validators import is_valid_file_type

def render_document_upload():
    st.markdown("### Document Input")
    uploaded_file = st.file_uploader(
        "Upload a document for analysis",
        type=[ext.replace('.', '') for ext in settings.SUPPORTED_DOCUMENT_TYPES]
    )
    
    if uploaded_file is not None:
        if is_valid_file_type(uploaded_file.name):
            return uploaded_file
        else:
            st.error("Invalid file format selected.")
            return None
    return None

def render_text_input():
    st.markdown("### Manual Text Input")
    text = st.text_area("Paste text here for processing", height=200)
    return text if text.strip() else None