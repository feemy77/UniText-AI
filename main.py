from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
import sys
from dotenv import load_dotenv

from features.grammar import check_grammar_and_spelling
load_dotenv()
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from config.settings import settings
from services.ai.gemini_provider import GeminiProvider
from features.summarization import summarize_document
from features.rewriting import rewrite_text
from features.qa import document_qa
from features.extraction import extract_entities
from features.translation import translate_text
from features.classification import classify_and_tag
from features.generation import generate_specialized_content
from features.security import detect_and_mask_pii

app = FastAPI(title="DocSmart AI API", description="Async endpoints for parallel users.")

try:
    gemini_key = os.getenv("GEMINI_API_KEY")
    if not gemini_key:
        print("Warning: GEMINI_API_KEY not found in .env file.")
    ai_provider = GeminiProvider(api_key=gemini_key)
except Exception as e:
    ai_provider = None
    print(f"Error initializing AI Provider: {e}")

class BaseRequest(BaseModel):
    text: str
class SummarizeRequest(BaseRequest):
    length: str = "Standard"
class RewriteRequest(BaseRequest):
    mode: str = "Rewrite"
class QARequest(BaseRequest):
    question: str
    total_pages: int = None
class TranslateRequest(BaseRequest):
    target_language: str
class GenerateRequest(BaseRequest):
    mode: str

@app.post("/api/summarize")
async def api_summarize(req: SummarizeRequest):
    try:
        return await summarize_document(ai_provider, req.text, req.length)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/rewrite")
async def api_rewrite(req: RewriteRequest):
    try:
        result = await rewrite_text(ai_provider, req.text, req.mode)
        return {"rewritten_text": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/qa")
async def api_qa(req: QARequest):
    try:
        result = await document_qa(ai_provider, req.text, req.question, total_pages=req.total_pages)
        return {"answer": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/extract")
async def api_extract(req: BaseRequest):
    try:
        # FIX FOR EXTRACTION BUG: 
        # extract_entities already returns a dict in the format {"entities": [...]}, 
        # so we don't need to call .to_dict() on it. We just return it directly.
        result_dict = await extract_entities(ai_provider, req.text)
        return result_dict
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/translate")
async def api_translate(req: TranslateRequest):
    try:
        result = await translate_text(ai_provider, req.text, req.target_language)
        return {"translated_text": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/classify")
async def api_classify(req: BaseRequest):
    try:
        return await classify_and_tag(ai_provider, req.text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/generate")
async def api_generate(req: GenerateRequest):
    try:
        result = await generate_specialized_content(ai_provider, req.text, req.mode)
        return {"generated_content": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/mask-pii")
async def api_mask_pii(req: BaseRequest):
    try:
        return await detect_and_mask_pii(ai_provider, req.text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
# FIX: Naya Grammar Route (ai_provider aur BaseRequest ke sath)
@app.post("/api/grammar")
async def api_grammar_check(req: BaseRequest):
    try:
        result = await check_grammar_and_spelling(ai_provider, req.text)
        if isinstance(result, dict):
            return result
        return {"corrected_text": result, "error_report": "", "error_count": 0}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))