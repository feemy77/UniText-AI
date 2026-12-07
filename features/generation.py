import re
from services.ai.base_provider import BaseAIProvider

def _prepare_generation_context(text: str, max_words: int = 2500) -> str:
    """Prepares clean context for generation while keeping key structure."""
    clean = re.sub(r'!\[[^\]]*\]\([^\)]*\)', '', text).strip()
    words = clean.split()
    if len(words) <= max_words:
        return clean
    # Smart multi-stage representation
    head = " ".join(words[:1200])
    mid_start = len(words) // 2 - 350
    mid = " ".join(words[mid_start:mid_start + 700])
    tail = " ".join(words[-600:])
    return f"{head}\n\n[... document content continues ...]\n\n{mid}\n\n[... document concluding section ...]\n\n{tail}"

async def generate_specialized_content(provider: BaseAIProvider, text: str, mode: str) -> str:
    """Generate specialized enterprise content with strict document grounding and structured templates."""
    if not text or not text.strip():
        return "Error: No text provided for content generation."

    context = _prepare_generation_context(text)

    mode_prompts = {
        "Meeting Notes & Action Items": (
            "You are an Executive Business Operations Assistant.\n"
            "Task: Generate structured Meeting Notes and Action Items based STRICTLY on the document.\n\n"
            "GROUNDING & CONTEXT RULES:\n"
            "- If the document is an actual meeting transcript, discussion, or call, format it as official Meeting Minutes.\n"
            "- If the document is NOT a meeting record (e.g. an invoice, technical specification, policy manual, or contract), DO NOT pretend a meeting took place or invent fake attendees. Instead, format the output as 'Operational & Actionable Review', explicitly stating the document nature and listing the real actionable steps, responsibilities, deadlines, and requirements stated in the text.\n\n"
            "OUTPUT STRUCTURE:\n"
            "1. **Document / Session Title & Context** (with Date/Reference ID if mentioned)\n"
            "2. **Key Discussion Points & Objectives**\n"
            "3. **Formal Decisions & Agreed Policies**\n"
            "4. **Action Items Table**:\n"
            "| Task / Deliverable | Owner / Responsible Party | Target Deadline / Phase | Details / Requirements |\n"
            "| :--- | :--- | :--- | :--- |\n"
            "(Populate every real actionable task from the text)\n"
        ),
        "Executive Brief": (
            "You are a Senior Strategic Advisor.\n"
            "Task: Generate a high-level, executive-ready Executive Brief based STRICTLY on the provided document.\n\n"
            "OUTPUT STRUCTURE:\n"
            "1. **Executive Summary**: High-impact opening summarizing the core purpose and scope.\n"
            "2. **Strategic Objectives & Scope**: What the document aims to achieve.\n"
            "3. **Key Findings & Critical Metrics**: Core numbers, statistics, benchmarks, and performance targets.\n"
            "4. **Operational Risks & Mitigations**: Identified vulnerabilities and mitigation plans.\n"
            "5. **Strategic Recommendations / Next Steps**: Clear next actions for leadership.\n\n"
            "GUIDELINES:\n"
            "- Write in formal, concise, executive language.\n"
            "- Do not include speculative opinions not backed by the document."
        ),
        "Generate FAQs": (
            "You are a Technical Knowledge & Customer Support Architect.\n"
            "Task: Generate a comprehensive, high-value list of Frequently Asked Questions (FAQs) based STRICTLY on the provided text.\n\n"
            "OUTPUT STRUCTURE:\n"
            "Divide into logical categories (e.g. General Overview, Operations & Process, SLAs & Targets, Policies & Security) where applicable.\n"
            "Format each FAQ clearly:\n"
            "**Q: [Clear, natural question a stakeholder, user, or auditor would ask]**\n"
            "**A:** [Direct, accurate answer citing facts, numbers, and specifics from the document]\n\n"
            "GUIDELINES:\n"
            "- Generate 6 to 10 meaningful FAQs covering the most critical aspects of the document.\n"
            "- Never fabricate answers not supported by the text."
        ),
        "Convert to Markdown Table": (
            "You are a Data Structuring & Tabulation Specialist.\n"
            "Task: Extract structured data points, comparisons, metrics, timelines, or entities from the text and convert them into one or more clean, professional Markdown Tables.\n\n"
            "GUIDELINES:\n"
            "- Identify key datasets, specifications, workflow stages, or financial/technical figures.\n"
            "- Format with clean headers, alignments, and descriptive columns.\n"
            "- If multiple distinct datasets exist, create separate labeled tables.\n"
            "- If the text is narrative, extract the key attributes, parameters, and values into a structured attribute-value or comparison table."
        )
    }

    prompt_instruction = mode_prompts.get(mode, mode_prompts["Executive Brief"])
    full_prompt = (
        f"{prompt_instruction}\n\n"
        "STRICT QUALITY RULES:\n"
        "- Generate output in clean, professional Markdown.\n"
        "- Do NOT add conversational filler (e.g., 'Here are the notes:'). Start directly with the content."
    )

    return await provider.generate_text(prompt=full_prompt, context=context)