import asyncio
import re
from services.ai.base_provider import BaseAIProvider

def chunk_document_text(text: str, max_chars: int = 3000) -> list[str]:
    """Chunks text by paragraphs instead of words to preserve Markdown Enters/Newlines and Tables."""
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

async def rewrite_text(provider: BaseAIProvider, text: str, mode: str) -> str:
    """Feature: Rewrite/Paraphrase text asynchronously with strict Markdown & Table protection."""
    if not text or not text.strip():
        return "No text provided."

    # FIX: Remove hidden page markers before rewriting so they don't appear in the output
    text = re.sub(r'(?im)^-{2,}\s*Page\s+\d+\s*-{2,}\s*\n?', '', text)

    # IMAGE MASKING: Mask Base64 and Markdown images before sending to AI
    # so they are not broken/corrupted during rewriting
    image_map = {}
    def mask_images(match):
        img_id = f"SYS-IMG-{len(image_map)}"
        image_map[img_id] = match.group(0).strip()
        return f"\n\n{img_id}\n\n"

    text = re.sub(r'!\[.*?\]\([^\)]+\)', mask_images, text, flags=re.DOTALL)
    text = re.sub(r'!\[.*?\]', mask_images, text)

    chunks = chunk_document_text(text, max_chars=3000)
    rewritten_sections = []

    for chunk in chunks:
        # If chunk is just an image placeholder, skip AI and pass through directly
        if re.match(r'^SYS-IMG-\d+$', chunk.strip()):
            rewritten_sections.append(f"\n\n{chunk.strip()}\n\n")
            continue

        # Strict prompt to enforce formatting retention while changing tone
        prompt = (
            f"Act as a professional AI editor. Please {mode.lower()} the following text.\n\n"
            "CRITICAL RULES:\n"
            "1. STRICT MARKDOWN PRESERVATION: You MUST keep all Markdown formatting exactly as is (Headings #, Bold **, etc).\n"
            "2. TABLE PROTECTION: If you see a Markdown table (using | and -), rewrite ONLY the text inside the cells. DO NOT remove, add, or break the pipe `|` boundaries or the `|---|---|` separator row. The table structure MUST remain perfectly aligned.\n"
            "3. SPACING: Preserve all original line breaks (Enters) and empty lines.\n"
            "4. DATA PROTECTION: DO NOT alter System IDs, dates, percentages, or numbers.\n"
            "5. IMAGE TAG PROTECTION: DO NOT translate, remove, or modify any system tags like `SYS-IMG-0`, `SYS-IMG-1`, etc. Leave them EXACTLY as they are on their own line.\n"
            "6. OUTPUT ONLY the rewritten text. No introductions, no conversational filler, and DO NOT wrap in ```markdown code blocks.\n\n"
            f"Text to rewrite:\n{chunk}"
        )
        
        success = False
        retries = 3
        while retries > 0 and not success:
            try:
                rewritten = await provider.generate_text(prompt=prompt)
                
                # Cleanup code block wrappers if Gemini adds them
                rewritten = rewritten.strip()
                if rewritten.startswith("```markdown"):
                    rewritten = rewritten[11:]
                if rewritten.startswith("```"):
                    rewritten = rewritten[3:]
                if rewritten.endswith("```"):
                    rewritten = rewritten[:-3]
                    
                rewritten_sections.append(f"{rewritten.strip()}\n\n")
                success = True
                await asyncio.sleep(2.0)
            except Exception as e:
                retries -= 1
                if retries > 0:
                    await asyncio.sleep(3.0)
                else:
                    raise RuntimeError(f"Rewriting failed: {str(e)}")

    final_rewritten_text = "".join(rewritten_sections).strip()

    # IMAGE UNMASKING: Restore all original image tags back into the rewritten text
    for img_id, img_tag in image_map.items():
        tag_num = img_id.split("-")[-1]
        pattern = re.compile(rf'\[?\s*SYS\s*[-_]\s*IMG\s*[-_]\s*{tag_num}\s*\]?', re.IGNORECASE)
        if pattern.search(final_rewritten_text):
            final_rewritten_text = pattern.sub(f"\n\n{img_tag}\n\n", final_rewritten_text)
        else:
            # Fallback: if AI dropped the tag, append image at end
            final_rewritten_text += f"\n\n{img_tag}\n\n"

    # Clean up extra blank lines
    final_rewritten_text = re.sub(r'\n{3,}', '\n\n', final_rewritten_text)

    return final_rewritten_text.strip()
