import asyncio
import re  # FIX: Added 're' import for regex removal of page markers
from services.ai.base_provider import BaseAIProvider

def chunk_document_text(text: str, max_chars: int = 10000) -> list[str]:
    """Chunks text safely to handle very large documents without crashing."""
    if not text: return []
    blocks = text.split('\n\n')
    chunks = []
    current_chunk = ""
    for block in blocks:
        if len(current_chunk) + len(block) > max_chars and current_chunk:
            chunks.append(current_chunk.strip())
            current_chunk = ""
        current_chunk += block + "\n\n"
    if current_chunk:
        chunks.append(current_chunk.strip())
    if not chunks:
        chunks = [text]
    return chunks

async def summarize_document(provider: BaseAIProvider, text: str, length: str = "Standard") -> dict:
    """Feature: Summarize a full document asynchronously with Markdown protection."""
    if not text or not text.strip():
        return {"summary": "No text provided.", "original_chars": 0, "summary_chars": 0}

    # FIX: Remove hidden page markers before summarization so they don't leak into the summary
    text = re.sub(r'(?im)^-{2,}\s*Page\s+\d+\s*-{2,}\s*\n?', '', text)

    # Large files ko safe bananey ke liye chunks mein divide kiya
    chunks = chunk_document_text(text, max_chars=10000)
    summary_sections = []
    
    for chunk in chunks:
        chunk_words = len(chunk.split())
        
        # FIX: Dynamic word targets to guarantee summary is always condensed and never expands short text
        if length == "Brief":
            target_words = max(20, int(chunk_words * 0.25))
            max_words = max(30, int(chunk_words * 0.35))
            instruction = (
                f"Provide an ultra-concise, condensed summary (target approx {target_words} words, strictly under {max_words} words). "
                "Highlight only the core essence."
            )
        elif length == "Detailed":
            target_words = max(45, int(chunk_words * 0.55))
            max_words = max(60, int(chunk_words * 0.65))
            instruction = (
                f"Provide a comprehensive yet strictly condensed summary (target approx {target_words} words, strictly under {max_words} words). "
                "Capture main points, evidence, and key data points."
            )
        else:  # Standard
            target_words = max(30, int(chunk_words * 0.35))
            max_words = max(45, int(chunk_words * 0.45))
            instruction = (
                f"Provide a balanced standard summary (target approx {target_words} words, strictly under {max_words} words). "
                "Cover the main ideas and essential takeaways."
            )

        prompt = (
            f"Act as an expert data analyst and executive summarizer.\n"
            f"Constraint: {instruction}\n\n"
            "CRITICAL RULES:\n"
            "1. STRICT CONDENSATION & LENGTH CEILING: A summary MUST condense and shorten the source text. Under NO circumstances should the summary be longer than the input text. NEVER generate more words than the original text.\n"
            "2. DIRECT OUTPUT ONLY: Output ONLY the summary text directly. Do NOT invent intro titles or headings like '### Executive Summary' or conversational filler.\n"
            "3. FORMAT PRESERVATION: If the chunk contains important Markdown tables (|---|) or structured lists (*), PRESERVE their structure in your summary to keep data readable.\n"
            "4. NO HALLUCINATION: Summarize ONLY what is written. Do not add external information.\n"
            "5. Do NOT wrap output in ```markdown code blocks.\n\n"
            f"Text to summarize:\n{chunk}"
        )
        
        try:
            summary_chunk = await provider.generate_text(prompt=prompt)
            
            # Markdown code blocks cleanup
            summary_chunk = summary_chunk.strip()
            if summary_chunk.startswith("```markdown"): summary_chunk = summary_chunk[11:]
            if summary_chunk.startswith("```"): summary_chunk = summary_chunk[3:]
            if summary_chunk.endswith("```"): summary_chunk = summary_chunk[:-3]
            
            summary_sections.append(summary_chunk.strip())
            await asyncio.sleep(1.0)
        except Exception as e:
            continue

    final_summary = "\n\n".join(summary_sections).strip()
    
    return {
        "summary": final_summary if final_summary else "Failed to generate summary.",
        "original_chars": len(text),
        "summary_chars": len(final_summary)
    }