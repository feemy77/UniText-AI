"""Lightweight frontend server for the DocSmart AI Web Studio.

Serves the modern HTML/CSS/JS frontend on http://127.0.0.1:3000,
proxies /api/* directly to the untouched FastAPI backend at http://127.0.0.1:8000/api/*,
and provides local file-parsing & DOCX/PDF export helpers.
"""

import asyncio
import os
import sys
import requests
import uvicorn
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from services.documents.text_extractor import extract_text_from_file, get_document_page_count
from services.markdown_pipeline import convert_to_markdown
from ui.exports import create_docx, create_pdf

BACKEND_BASE = "http://127.0.0.1:8000"
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend")

web_app = FastAPI(title="DocSmart AI Web Studio")


class ExportRequest(BaseModel):
    text: str
    target_lang: str | None = None
    filename: str = "document"


@web_app.get("/")
async def serve_index():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


@web_app.get("/local/health")
async def local_health():
    def _check():
        try:
            r = requests.get(f"{BACKEND_BASE}/openapi.json", timeout=1.5)
            return r.status_code == 200
        except Exception:
            return False

    online = await asyncio.to_thread(_check)
    return {"backend_online": online, "backend_url": f"{BACKEND_BASE}/api"}


@web_app.post("/api/{endpoint}")
async def proxy_api(endpoint: str, request: Request):
    """Forward /api/* requests directly to main.py without altering schemas."""
    body = await request.json()

    def _forward():
        return requests.post(f"{BACKEND_BASE}/api/{endpoint}", json=body, timeout=120)

    try:
        resp = await asyncio.to_thread(_forward)
        try:
            data = resp.json()
        except Exception:
            data = {"detail": resp.text}
        return JSONResponse(content=data, status_code=resp.status_code)
    except requests.exceptions.ConnectionError:
        return JSONResponse(
            content={"detail": "Cannot connect to FastAPI backend at http://127.0.0.1:8000. Please ensure uvicorn main:app is running."},
            status_code=503,
        )
    except requests.exceptions.Timeout:
        return JSONResponse(
            content={"detail": f"Request to /api/{endpoint} timed out."},
            status_code=504,
        )


@web_app.post("/local/parse-file")
async def parse_uploaded_file(file: UploadFile = File(...)):
    """Extract structured Markdown text and page count from .pdf, .docx, or .txt."""
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in {".pdf", ".docx", ".txt"}:
        raise HTTPException(status_code=400, detail="Unsupported file type. Please upload .pdf, .docx, or .txt.")

    file_bytes = await file.read()
    try:
        raw_text = await asyncio.to_thread(extract_text_from_file, file.filename, file_bytes)
        md_text = await asyncio.to_thread(convert_to_markdown, raw_text, file.filename)
        total_pages = await asyncio.to_thread(get_document_page_count, file.filename, file_bytes)
        return {
            "filename": file.filename,
            "text": md_text,
            "total_pages": total_pages,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to parse document: {exc}")


@web_app.post("/local/export-docx")
async def export_docx_endpoint(req: ExportRequest):
    docx_bytes = await asyncio.to_thread(create_docx, req.text, req.target_lang)
    if not docx_bytes:
        raise HTTPException(status_code=400, detail="Nothing to export.")
    safe_name = req.filename.replace('"', "")
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}.docx"'},
    )


@web_app.post("/local/export-pdf")
async def export_pdf_endpoint(req: ExportRequest):
    pdf_bytes = await asyncio.to_thread(create_pdf, req.text, req.target_lang)
    if not pdf_bytes:
        raise HTTPException(
            status_code=501,
            detail="wkhtmltopdf is not installed on this machine; using browser print fallback.",
        )
    safe_name = req.filename.replace('"', "")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}.pdf"'},
    )


if os.path.isdir(FRONTEND_DIR):
    web_app.mount("/assets", StaticFiles(directory=FRONTEND_DIR), name="assets")


if __name__ == "__main__":
    uvicorn.run(web_app, host="127.0.0.1", port=3000)
