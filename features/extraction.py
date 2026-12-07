import json
import re
import asyncio
from services.ai.base_provider import BaseAIProvider

def chunk_text(text: str, max_words: int = 600) -> list:
    """Lines ko tora baghair chunks banata hai taake tables aur lists sahi rahein."""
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

def _table_people(text: str) -> list:
    """Markdown tables mein 'Name' column se saare logon ke naam nikalta hai."""
    people = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("|") and line.endswith("|"):
            headers = [h.strip().lower() for h in line.strip("|").split("|")]
            name_idx = next((k for k, h in enumerate(headers) if h in ("name", "employee", "employee name", "full name", "person", "naam")), None)
            j = i + 1
            while j < len(lines) and lines[j].strip().startswith("|"):
                row = lines[j].strip()
                if name_idx is not None and not re.match(r'^\|[\s\-:|]+\|$', row):
                    cells = [c.strip() for c in row.strip("|").split("|")]
                    if name_idx < len(cells) and cells[name_idx]:
                        people.append(cells[name_idx])
                j += 1
            i = j
            continue
        i += 1
    return people

def _regex_entities(text: str) -> dict:
    """Emails, phones, URLs ko regex se pakka nikalna (AI miss na kare)."""
    return {
        "Emails": re.findall(r'[\w\.\+\-]+@[\w\-]+\.[\w\.\-]+', text),
        "Phone Numbers": re.findall(r'(?:\+92[\s\-]?|0)3\d{2}[\s\-]?\d{7}|\+\d{1,3}[\s\-]?\(?\d{2,4}\)?[\s\-]?\d{3,4}[\s\-]?\d{3,4}', text),
        "URLs": re.findall(r'https?://[^\s\)\]|>]+|www\.[^\s\)\]|>]+', text),
    }

async def extract_entities(provider: BaseAIProvider, text: str) -> dict:
    """Extract entities from the ENTIRE document across all chunks with validation."""
    if not text or not text.strip():
        return {"entities": [{"Category": "System Error", "Extracted Value": "No text provided."}]}

    # Base64 images ko hata dein taake tokens waste na hon
    text = re.sub(r'!\[[^\]]*\]\([^\)]*\)', '', text)
        
    chunks = chunk_text(text, max_words=600)
    total_chunks = len(chunks)
    processed_chunks = 0
    all_rows = []
    
    prompt = (
        "You are a high-precision, strict Data Extraction Engine.\n"
        "Extract entities from this section into the following JSON schema:\n"
        "{\n"
        '    "People": ["Full human names only, e.g. Ali Raza, Elon Musk"],\n'
        '    "Organizations": ["Companies, institutions, platforms, authoring groups, e.g. Apple, Applied AI Quality Group, AI Document Intelligence Platform"],\n'
        '    "Teams and Departments": ["Internal teams, departments, e.g. Platform Team, Support Engineering, Analytics Team"],\n'
        '    "Locations": ["Actual factual geographic cities, countries, venues, e.g. Islamabad, Lahore. NEVER extract places from hypothetical questions or negative examples like questions asking what is the capital of France"],\n'
        '    "Dates": ["Specific calendar dates or years ONLY, e.g. September 10, 2026, 15 March 2025. NEVER classify durations or deadlines like 2 weeks, 3 weeks, 15 minutes as Dates"],\n'
        '    "Durations and Timeframes": ["Time periods, turnaround targets, e.g. 2 weeks, 3 weeks, 15 minutes, 1 hour, 4 hours"],\n'
        '    "Document and Project Codes": ["Specific document codes, reference IDs, project/pilot names, e.g. QA-TEST-2026-017, Northstar Customer Support Pilot"],\n'
        '    "Emails": [],\n'
        '    "Phone Numbers": [],\n'
        '    "URLs": [],\n'
        '    "Monetary Values": ["$50 billion", "Rs. 25,000,000"],\n'
        '    "Event Names": ["Formal conferences, summits, workshops only, e.g. Annual Tech Summit 2025"]\n'
        "}\n"
        "CRITICAL RULES:\n"
        "- Extract accurately from regular text and Markdown tables (| Property | Value |).\n"
        "- Dates must ONLY be calendar dates. Durations (e.g. 2 weeks, 3 weeks) MUST go into Durations and Timeframes.\n"
        "- Do NOT extract words from hypothetical test queries or negative test questions (e.g. questions asking 'what is the capital of France?').\n"
        "- Copy values exactly as written in the text.\n"
        "- Respond ONLY with a valid JSON object. Leave list empty [] if none found in this section."
    )
    
    for chunk in chunks:
        retries = 3
        while retries > 0:
            try:
                raw_response = await provider.generate_text(prompt=prompt, context=chunk)
                cleaned = raw_response.strip()
                cleaned = re.sub(r'^```(?:json)?', '', cleaned).strip()
                cleaned = re.sub(r'```$', '', cleaned).strip()
                
                match = re.search(r'\{.*\}', cleaned, re.DOTALL)
                if match:
                    cleaned = match.group(0)
                cleaned = re.sub(r',\s*([\]\}])', r'\1', cleaned)  # trailing commas
                    
                data = json.loads(cleaned)
                
                if isinstance(data, dict):
                    for category, items in data.items():
                        if isinstance(items, list) and items:
                            for item in items:
                                all_rows.append({"Category": str(category).strip(), "Extracted Value": str(item).strip()})
                        elif isinstance(items, str) and items.strip():
                            all_rows.append({"Category": str(category).strip(), "Extracted Value": str(items).strip()})
                
                processed_chunks += 1
                await asyncio.sleep(0.5)
                break
            except Exception:
                retries -= 1
                if retries > 0:
                    await asyncio.sleep(2.0)

    # 🚀 Deterministic supplements: table ke naam aur regex se emails/phones/URLs
    for person in _table_people(text):
        all_rows.append({"Category": "Names", "Extracted Value": person})
    for cat, vals in _regex_entities(text).items():
        for v in vals:
            all_rows.append({"Category": cat, "Extracted Value": v.strip().rstrip('.,;')})

    cat_map = {
        "people": "Names",
        "person": "Names",
        "name": "Names",
        "names": "Names",
        "duration": "Duration",
        "durations": "Duration",
        "durations and timeframes": "Duration",
        "timeframes": "Duration",
        "organization": "Organizations",
        "organizations": "Organizations",
        "teams and departments": "Organizations",
        "team": "Organizations",
        "teams": "Organizations",
        "location": "Locations",
        "locations": "Locations",
        "date": "Dates",
        "dates": "Dates",
        "email": "Emails",
        "emails": "Emails",
        "phone": "Phone Numbers",
        "phone number": "Phone Numbers",
        "phone numbers": "Phone Numbers",
        "phones": "Phone Numbers",
        "url": "URLs",
        "urls": "URLs",
        "monetary value": "Monetary Values",
        "monetary values": "Monetary Values",
        "amount": "Monetary Values",
        "amounts": "Monetary Values",
        "document and project codes": "Document and Project Codes",
        "project codes": "Document and Project Codes",
        "event names": "Event Names",
        "events": "Event Names",
    }

    if all_rows:
        grouped = {}
        for row in all_rows:
            raw_cat = str(row.get("Category", "")).strip()
            val = str(row.get("Extracted Value", "")).strip()
            if not val or val.lower() in ("none", "n/a", "null", "[]"):
                continue

            cat = cat_map.get(raw_cat.lower(), raw_cat)

            # Reclassify duration leaks if mistakenly put into Dates
            if cat == "Dates" and re.search(r'\b(?:weeks?|days?|hours?|mins?|minutes?|months?)\b', val, re.I) and not re.search(r'\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|\d{4})\b', val, re.I):
                cat = "Duration"

            if cat not in grouped:
                grouped[cat] = []
            if val not in grouped[cat]:
                grouped[cat].append(val)

        category_order = [
            "Organizations",
            "Names",
            "Dates",
            "Duration",
            "Locations",
            "Document and Project Codes",
            "Emails",
            "Phone Numbers",
            "URLs",
            "Monetary Values",
            "Event Names"
        ]
        
        # Sort by predefined priority order
        sorted_cats = [c for c in category_order if c in grouped and grouped[c]]
        for c in grouped:
            if c not in sorted_cats and grouped[c]:
                sorted_cats.append(c)

        final_rows = [
            {"Category": cat, "Extracted Value": "; ".join(grouped[cat])}
            for cat in sorted_cats
        ]
        return {"entities": final_rows} if final_rows else {"entities": [{"Category": "Info", "Extracted Value": "No entities found in the document."}]}
    else:
        return {"entities": [{"Category": "Info", "Extracted Value": "No entities found in the document."}]}