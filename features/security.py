import json
import re
import asyncio
from services.ai.base_provider import BaseAIProvider

def _chunk_text(text: str, max_words: int = 700) -> list:
    """Paragraph-safe text chunker for long documents."""
    lines = text.splitlines()
    chunks, current, count = [], [], 0
    for line in lines:
        w = len(line.split())
        if count + w > max_words and current:
            chunks.append("\n".join(current))
            current, count = [], 0
        current.append(line)
        count += w
    if current:
        chunks.append("\n".join(current))
    return [c for c in chunks if c.strip()]

def _regex_redact_sweep(text: str) -> tuple[str, list]:
    """Deterministic regex pass to catch common structured PII (double-lock security)."""
    detected = []
    
    # 1. API Keys
    for m in re.finditer(r'\b(?:sk-[a-zA-Z0-9_\-]{20,}|AIza[0-9A-Za-z\-_]{35})\b', text):
        val = m.group(0)
        if val not in detected:
            detected.append(val)
        text = text.replace(val, "[REDACTED]")

    # 2. Credit Cards
    for m in re.finditer(r'\b(?:\d{4}[ -]?){3}\d{4}\b', text):
        val = m.group(0)
        if val not in detected:
            detected.append(val)
        text = text.replace(val, "[REDACTED]")

    # 3. CNIC / National ID
    for m in re.finditer(r'\b\d{5}-\d{7}-\d\b', text):
        val = m.group(0)
        if val not in detected:
            detected.append(val)
        text = text.replace(val, "[REDACTED]")

    # 4. IBAN
    for m in re.finditer(r'\b[A-Z]{2}\d{2}[A-Za-z0-9]{12,30}\b', text):
        val = m.group(0)
        if val not in detected:
            detected.append(val)
        text = text.replace(val, "[REDACTED]")

    # 5. Emails
    for m in re.finditer(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text):
        val = m.group(0)
        if val not in detected:
            detected.append(val)
        text = text.replace(val, "[REDACTED]")

    # 6. Phone Numbers (Pakistan & International)
    for m in re.finditer(r'(?:\+92[\s\-]?|0)3\d{2}[\s\-]?\d{7}|\+\d{1,3}[\s\-]?\(?\d{2,4}\)?[\s\-]?\d{3,4}[\s\-]?\d{3,4}', text):
        val = m.group(0)
        if val not in detected:
            detected.append(val)
        text = text.replace(val, "[REDACTED]")

    # 7. Explicit Passwords & OTP / PIN
    for m in re.finditer(r'(?i)\b(?:password|pass|passwd|pwd)\s*[:=]\s*([^\s,;]+)', text):
        val = m.group(1)
        if val and val != "[REDACTED]" and val not in detected:
            detected.append(val)
            text = text.replace(val, "[REDACTED]")
            
    for m in re.finditer(r'(?i)\b(?:otp|cvv|cvc|pin|atm pin)\s*[:=]?\s*(\d{3,6})\b', text):
        val = m.group(1)
        if val and val != "[REDACTED]" and val not in detected:
            detected.append(val)
            text = text.replace(val, "[REDACTED]")

    return text, detected

async def detect_and_mask_pii(provider: BaseAIProvider, text: str) -> dict:
    """Detect and mask sensitive personally identifiable information (PII) with hybrid AI + deterministic security."""
    if not text or not text.strip():
        return {"detected_pii": [], "masked_text": "", "redaction_count": 0}

    # Step 1: Deterministic regex sweep first
    partially_masked, regex_detected = _regex_redact_sweep(text)

    # Step 2: Intelligent AI sweep on chunks to catch contextual PII (Home addresses, person names, complex passwords, accounts)
    chunks = _chunk_text(partially_masked, max_words=700)
    ai_detected_all = []
    masked_chunks = []

    prompt = (
        "You are an Enterprise Privacy & Data Sanitization Engine.\n"
        "Scan the text strictly for sensitive Personal Identifiable Information (PII) or confidential secrets:\n"
        "- Passwords, credentials, secrets, private tokens, API keys\n"
        "- Bank account numbers, credit cards, IBAN, transaction PINs, OTP\n"
        "- Physical home addresses, residential locations\n"
        "- National ID (CNIC), Passport numbers, personal ID numbers\n"
        "- Personal phone numbers and personal email addresses\n"
        "DO NOT mask non-sensitive general words, headings, labels, or public words like 'BILL', 'Tax', 'Date', 'Amount Due', 'User ID', or company names.\n\n"
        "INSTRUCTIONS:\n"
        "1. List all detected sensitive items in 'detected_pii' as an array of exact strings.\n"
        "2. In 'masked_text', return the text of this section with only the sensitive values replaced by '[REDACTED]'.\n"
        "3. Preserve all other text and formatting verbatim.\n\n"
        "Respond EXCLUSIVELY as a valid JSON object matching:\n"
        "{\n"
        '    "detected_pii": ["secret_value1", "secret_value2"],\n'
        '    "masked_text": "section text with [REDACTED] replacing sensitive values"\n'
        "}\n"
        "Do not include code fence blocks or commentary."
    )

    for chunk in chunks:
        retries = 2
        while retries > 0:
            try:
                raw = await provider.generate_text(prompt=prompt, context=chunk)
                cleaned = raw.strip()
                cleaned = re.sub(r'^```(?:json)?', '', cleaned).strip()
                cleaned = re.sub(r'```$', '', cleaned).strip()

                match = re.search(r'\{.*\}', cleaned, re.DOTALL)
                if match:
                    cleaned = match.group(0)
                cleaned = re.sub(r',\s*([\]\}])', r'\1', cleaned)

                data = json.loads(cleaned)
                if isinstance(data, dict):
                    detected = data.get("detected_pii", [])
                    if isinstance(detected, list):
                        for d in detected:
                            if isinstance(d, dict):
                                val = str(d.get("value") or d.get("entity") or d.get("text") or d.get("val") or "").strip()
                            else:
                                val = str(d).strip()
                            if val and val != "[REDACTED]":
                                ai_detected_all.append(val)
                    elif isinstance(detected, str) and detected.strip():
                        ai_detected_all.append(detected.strip())

                    c_masked = str(data.get("masked_text", chunk))
                    masked_chunks.append(c_masked)
                    break
            except Exception:
                retries -= 1
                if retries == 0:
                    masked_chunks.append(chunk)
                await asyncio.sleep(0.5)

    final_masked = "\n\n".join(masked_chunks) if masked_chunks else partially_masked

    # Step 3: Combine all detected items uniquely
    all_detected = []
    for item in regex_detected + ai_detected_all:
        if item and item != "[REDACTED]" and item not in all_detected:
            all_detected.append(item)

    # Step 4: Final safety enforcement: ensure every detected entity is definitely replaced in final_masked
    for item in all_detected:
        if item in final_masked:
            final_masked = final_masked.replace(item, "[REDACTED]")

    return {
        "detected_pii": all_detected,
        "masked_text": final_masked,
        "redaction_count": len(all_detected)
    }