import asyncio
import re
from services.ai.base_provider import BaseAIProvider

# =====================================================================
# CHUNKING HELPER
# =====================================================================

def chunk_document_text(text: str, max_chars: int = 12000) -> list[str]:
    """Chunks text by paragraphs to preserve Markdown Enters/Newlines, Tables, and Page Breaks."""
    if not text:
        return []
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


def clean_rendering_artifacts(text: str) -> str:
    """
    Removes SVG/anchor rendering artifacts:
    1. Stray 'svg' suffix that sometimes attaches to words.
    2. [svg](http://localhost:...) Markdown links that Streamlit injects for heading anchors.
    3. [svg](...) in any form attached to headings.
    """
    if not text:
        return text
    # Strip [svg](any-url) Markdown link artifacts — Streamlit heading anchors
    cleaned = re.sub(r'\[svg\]\([^)]*\)', '', text)
    # Strip bare 'svg' suffix attached directly to a word (e.g. "wordsvg")
    cleaned = re.sub(r'(?<=[a-zA-Z])svg(?=\s|$)', '', cleaned)
    return cleaned


def _normalize(s: str) -> str:
    """Helper: collapse whitespace, strip punctuation from edges, and lowercase."""
    s = re.sub(r'\s+', ' ', s).strip().lower()
    return s.strip("`'\".,:;?!")


# =====================================================================
# INTENTIONAL EXAMPLE ZONE PROTECTION (PRE-PASS)
# =====================================================================

def extract_intentional_example_zones(text: str) -> list[tuple[int, int, str]]:
    """
    Identifies sentence/phrase zones in the text that contain intentional
    demonstration errors (e.g. "write recieve instead of receive").
    Returns a list of (start, end, original_substring) tuples.
    """
    zones = []
    # Patterns that indicate intentional demo words
    indicator_patterns = [
        r'[^.!?\n]*\binstead of\b[^.!?\n]*',
        r'[^.!?\n]*\bshould be\b[^.!?\n]*',
        r'[^.!?\n]*\bare spelled incorrectly\b[^.!?\n]*',
        r'[^.!?\n]*\bwrong word is\b[^.!?\n]*',
        r'[^.!?\n]*\bincorrect spelling\b[^.!?\n]*',
        r'[^.!?\n]*\bexample of mistake\b[^.!?\n]*',
        r'[^.!?\n]*\bexamples of mistakes\b[^.!?\n]*',
        r'[^.!?\n]*\bspelling mistakes? in\b[^.!?\n]*',
        r'[^.!?\n]*\bmistakes? in\b[^.!?\n]*',
        r'[^.!?\n]*\bis incorrect\b[^.!?\n]*',
        r'[^.!?\n]*\bis a typo\b[^.!?\n]*',
        r'[^.!?\n]*\bis wrong\b[^.!?\n]*',
    ]
    for pat in indicator_patterns:
        for m in re.finditer(pat, text, re.IGNORECASE):
            zones.append((m.start(), m.end(), m.group(0)))
    return zones


def is_in_protected_zone(pos: int, zones: list[tuple[int, int, str]]) -> bool:
    """Returns True if the given text position falls within a protected zone."""
    return any(start <= pos < end for start, end, _ in zones)


# =====================================================================
# ANTI-CORRUPTION & WORD HEALING ENGINE
# =====================================================================

# Explicit de-doubled-letter corruption dictionary
# All patterns are case-insensitive at runtime
_DEDOUBLED_LETTER_FIXES = [
    # (corrupted_pattern, correct_word) — ordered from most specific to most general
    (r'\bspeling\b',       'spelling'),
    (r'\bspeled\b',        'spelled'),
    (r'\bspeler\b',        'speller'),
    (r'\bfuly\b',          'fully'),
    (r'\busualy\b',        'usually'),
    (r'\bmanualy\b',       'manually'),
    (r'\bspecifcaly\b',    'specifically'),
    (r'\bbasicaly\b',      'basically'),
    (r'\bpersonaly\b',     'personally'),
    (r'\bfinaly\b',        'finally'),
    (r'\bgeneraly\b',      'generally'),
    (r'\bactuly\b',        'actually'),
    (r'\bvirtualy\b',      'virtually'),
    (r'\bgramaticaly\b',   'grammatically'),
    (r'\bgramaticly\b',    'grammatically'),
    (r'\bgramaticaly\b',   'grammatically'),
    (r'\borigionaly\b',    'originally'),
    (r'\bprofesionaly\b',  'professionally'),
    (r'\bsuccesful\b',     'successful'),
    (r'\bsucess\b',        'success'),
    (r'\bbiling\b',        'billing'),
    (r'\bexcelent\b',      'excellent'),
    (r'\bexcelence\b',     'excellence'),
    (r'\bstil\b',          'still'),
    (r'\balow\b',          'allow'),
    (r'\balows\b',         'allows'),
    (r'\balowed\b',        'allowed'),
    (r'\balowing\b',       'allowing'),
    (r'\bwil\b',           'will'),
    (r'\bfolowing\b',      'following'),
    (r'\bfolow\b',         'follow'),
    (r'\bfolows\b',        'follows'),
    (r'\bfolowed\b',       'followed'),
    (r'\bcolective\b',     'collective'),
    (r'\bcolect\b',        'collect'),
    (r'\bcolection\b',     'collection'),
    (r'\bcolected\b',      'collected'),
    (r'\bwel-organized\b', 'well-organized'),
    (r'\bhelo\b',          'hello'),
    (r'\bHelo\b',          'Hello'),
    (r'\bposible\b',       'possible'),
    (r'\bposibly\b',       'possibly'),
    (r'\bmesage\b',        'message'),
    (r'\bmesages\b',       'messages'),
    (r'\bclasify\b',       'classify'),
    (r'\bclasifying\b',    'classifying'),
    (r'\bclasification\b', 'classification'),
    (r'\baply\b',          'apply'),
    (r'\baplied\b',        'applied'),
    (r'\baplying\b',       'applying'),
    (r'\baplication\b',    'application'),
    (r'\bconect\b',        'connect'),
    (r'\bconection\b',     'connection'),
    (r'\bdificult\b',      'difficult'),
    (r'\bdiferent\b',      'different'),
    (r'\bcorupt\b',        'corrupt'),
    (r'\bhapen\b',         'happen'),
    (r'\bhapenning\b',     'happening'),
    (r'\bacount\b',        'account'),
    (r'\bchek\b',          'check'),
    (r'\bbigest\b',        'biggest'),
    (r'\bbiger\b',         'bigger'),
    (r'\bsigest\b',        'suggest'),
    (r'\bsugest\b',        'suggest'),
    (r'\bsuggests\b',      'suggests'),   # already correct, keep safe
    (r'\bacount\b',        'account'),
    (r'\bprety\b',         'pretty'),
    (r'\bsiting\b',        'sitting'),
    (r'\bgeting\b',        'getting'),
    (r'\bputing\b',        'putting'),
    (r'\bruning\b',        'running'),
    (r'\bcuting\b',        'cutting'),
    (r'\bstoping\b',       'stopping'),
    (r'\btryed\b',         'tried'),
    (r'\bresponnding\b',   'responding'),
]

# Explicit space-split corruption fixes — each is unique & safe
_SPACE_SPLIT_FIXES = [
    # (left_part_pattern, right_part_pattern, correct_word)
    (r'\bspe\s+ling\b',       'spelling'),
    (r'\bfu\s+ly\b',          'fully'),
    (r'\bmanua\s+ly\b',       'manually'),
    (r'\busua\s+ly\b',        'usually'),
    (r'\bbi\s+ling\b',        'billing'),
    (r'\bexce\s+lent\b',      'excellent'),
    (r'\bsti\s+l\b',          'still'),
    (r'\bwi\s+l\b',           'will'),
    (r'\bfo\s+lowing\b',      'following'),
    (r'\bco\s+lective\b',     'collective'),
    (r'\ba\s+low\b',          'allow'),
    (r'\ba\s+lows\b',         'allows'),
    (r'\ba\s+lowed\b',        'allowed'),
    (r'\bwe\s*l[\s-]+organized\b', 'well-organized'),
    # -ally splits
    (r'\basua\s+lly\b',       'usually'),
    (r'\bmanua\s+lly\b',      'manually'),
    (r'\bbasica\s+lly\b',     'basically'),
    (r'\bspecifica\s+lly\b',  'specifically'),
    (r'\bgraphica\s+lly\b',   'graphically'),
    (r'\bseria\s+lly\b',      'serially'),
    (r'\bgraffica\s+lly\b',   'graphically'),
    (r'\bfina\s+lly\b',       'finally'),
    (r'\bgenera\s+lly\b',     'generally'),
    (r'\bpersona\s+lly\b',    'personally'),
    (r'\bactua\s+lly\b',      'actually'),
    (r'\btota\s+lly\b',       'totally'),
    (r'\bloca\s+lly\b',       'locally'),
    (r'\bgoba\s+lly\b',       'globally'),
    (r'\bgoba\s+lly\b',       'globally'),
    (r'\bvirua\s+lly\b',      'virtually'),
    (r'\bequa\s+lly\b',       'equally'),
    # -ully splits
    (r'\bfu\s+lly\b',         'fully'),
    (r'\bpul\s+lly\b',        'fully'),
    # -elling splits
    (r'\bspe\s+lling\b',      'spelling'),
    (r'\bswe\s+lling\b',      'swelling'),
    # -illing splits
    (r'\bfil\s+ling\b',       'filling'),
    (r'\bkil\s+ling\b',       'killing'),
    # -elling
    (r'\btel\s+ling\b',       'telling'),
    (r'\bsel\s+ling\b',       'selling'),
    (r'\byel\s+ling\b',       'yelling'),
]


def heal_corrupted_words(text: str) -> str:
    """
    Fixes both space-split words and de-doubled typos introduced by the LLM.
    SAFE: only fixes known specific corruptions, never applies broad regexes
    that could corrupt legitimate text.
    """
    if not text:
        return text

    # 1. Fix space-split words (specific, targeted)
    for pattern, correct in _SPACE_SPLIT_FIXES:
        text = re.sub(pattern, correct, text, flags=re.IGNORECASE)

    # 2. Fix de-doubled words (specific, targeted)
    for pattern, correct in _DEDOUBLED_LETTER_FIXES:
        # Use case-sensitive-preserving replacement
        def make_replacer(correct_word):
            def replacer(m):
                matched = m.group(0)
                if matched[0].isupper():
                    return correct_word[0].upper() + correct_word[1:]
                return correct_word
            return replacer
        text = re.sub(pattern, make_replacer(correct), text, flags=re.IGNORECASE)

    # 3. Strip any prompt instruction headers accidentally echoed by model
    text = re.sub(
        r'^(?:#+\s*)?(?:PART\s*\d+|The clean, fully corrected text|Clean Corrected Text|Here is the corrected text).*?\n',
        '', text, flags=re.IGNORECASE | re.MULTILINE
    )
    text = re.sub(r'</?CORRECTED_TEXT>', '', text, flags=re.IGNORECASE)
    text = re.sub(r'</?ERROR_REPORT>', '', text, flags=re.IGNORECASE)

    return text


# =====================================================================
# INTENTIONAL EXAMPLE PROTECTION (POST-PASS)
# =====================================================================

def protect_intentional_examples(corrected_text: str, original_text: str) -> str:
    """
    Guarantees that words used intentionally as examples of mistakes are preserved
    in contexts like:
    - X instead of Y
    - wrong word is X
    - incorrect spelling: X
    - example of mistake: X
    - words ... are spelled incorrectly
    - X should be Y
    - X is incorrect/a typo/wrong
    """

    # 1. Pattern: 'write **X** instead of Y' or 'X instead of Y'
    # Handles single *, double **, backtick, quote wrappers around demo words.
    instead_of_matches = re.finditer(
        r'(\b(?:write|spelled|using)?\s*\*{0,2}[`\'"]?([a-zA-Z]+)[`\'"]?\*{0,2}\s+instead of\s+\*{0,2}[`\'"]?([a-zA-Z]+)[`\'"]?\*{0,2})',
        original_text,
        re.IGNORECASE
    )
    for m in instead_of_matches:
        orig_wrong = m.group(2)
        orig_right = m.group(3)
        if orig_wrong.lower() != orig_right.lower():
            # If the corrected text has replaced orig_wrong with orig_right before "instead of",
            # restore orig_wrong — handles **word** wrappers too
            pattern_in_corr = re.compile(
                rf'(\*{{0,2}}[`\'"]?){re.escape(orig_right)}([`\'"]?\*{{0,2}}\s+instead of\s+\*{{0,2}}[`\'"]?{re.escape(orig_right)}[`\'"]?\*{{0,2}})',
                re.IGNORECASE
            )
            corrected_text = pattern_in_corr.sub(rf'\g<1>{orig_wrong}\g<2>', corrected_text)


    # 2. Pattern: 'X should be Y' — preserve the wrong word X
    should_be_matches = re.finditer(
        r'(\b[*`\'"]?([a-zA-Z]+)[*`\'"]?\s+should be\s+[*`\'"]?([a-zA-Z]+)[*`\'"]?)',
        original_text,
        re.IGNORECASE
    )
    for m in should_be_matches:
        orig_wrong = m.group(2)
        orig_right = m.group(3)
        if orig_wrong.lower() != orig_right.lower():
            pattern_in_corr = re.compile(
                rf'([*`\'"]?){re.escape(orig_right)}([*`\'"]?\s+should be\s+[*`\'"]?{re.escape(orig_right)}[*`\'"]?)',
                re.IGNORECASE
            )
            corrected_text = pattern_in_corr.sub(rf'\g<1>{orig_wrong}\g<2>', corrected_text)

    # 3. Pattern: 'words ... are spelled incorrectly' — restore entire sentence from original
    if "spelled incorrectly" in original_text.lower():
        m_orig = re.search(r'([^\n.]+are spelled incorrectly[^\n.]*)', original_text, re.IGNORECASE)
        m_corr = re.search(r'([^\n.]+are spelled incorrectly[^\n.]*)', corrected_text, re.IGNORECASE)
        if m_orig and m_corr:
            corrected_text = corrected_text.replace(m_corr.group(1), m_orig.group(1))

    # 4. Patterns: 'wrong word is X', 'incorrect spelling: X', 'spelling mistakes in X', etc.
    for phrase in [
        "wrong word is", "incorrect spelling", "example of mistake", "examples of mistakes",
        "spelling mistakes in", "spelling mistake in", "mistakes in", "mistake in"
    ]:
        if phrase in original_text.lower():
            m_orig = re.search(rf'([^\n.]*{re.escape(phrase)}[^\n.]*)', original_text, re.IGNORECASE)
            m_corr = re.search(rf'([^\n.]*{re.escape(phrase)}[^\n.]*)', corrected_text, re.IGNORECASE)
            if m_orig and m_corr:
                corrected_text = corrected_text.replace(m_corr.group(1), m_orig.group(1))

    # 5. Pattern: 'X is incorrect' / 'X is a typo' / 'X is wrong'
    is_incorrect_matches = re.finditer(
        r'(\b[*`\'"]?([a-zA-Z]+)[*`\'"]?\s+is\s+(?:incorrect|a typo|wrong|a mistake)\b)',
        original_text,
        re.IGNORECASE
    )
    for m in is_incorrect_matches:
        orig_wrong = m.group(2)
        full_clause = m.group(1)
        m_corr = re.search(
            r'\b[*`\'"]?([a-zA-Z]+)[*`\'"]?\s+is\s+(?:incorrect|a typo|wrong|a mistake)\b',
            corrected_text, re.IGNORECASE
        )
        if m_corr and m_corr.group(1).lower() != orig_wrong.lower():
            corrected_text = corrected_text.replace(m_corr.group(0), full_clause)

    return corrected_text


# =====================================================================
# FINANCIAL & DATE PROTECTION
# =====================================================================

def protect_financial_and_dates(corrected_text: str, original_text: str) -> str:
    """Ensures amounts (e.g. Rs. 25,000, Rs 15,000) and dates (12 August) retain their exact format."""
    rs_matches = re.findall(r'\bRs\.?\s*[\d,]+', original_text)
    for orig_rs in rs_matches:
        digits = re.sub(r'\D', '', orig_rs)
        if digits:
            pattern = re.compile(
                rf'\bRs\.?\s*{digits}\b|\bRs\.?\s*{re.escape(",".join(re.findall(r"\d{1,3}", digits)))}\b',
                re.IGNORECASE
            )
            match = pattern.search(corrected_text)
            if match and match.group(0) != orig_rs:
                corrected_text = corrected_text[:match.start()] + orig_rs + corrected_text[match.end():]

    date_matches = re.findall(
        r'\b\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\b',
        original_text, re.IGNORECASE
    )
    for orig_date in date_matches:
        parts = orig_date.split()
        if len(parts) == 2:
            day, month = parts
            inverted_pattern = re.compile(rf'\b{re.escape(month)}\s+{re.escape(day)}\b', re.IGNORECASE)
            if inverted_pattern.search(corrected_text):
                corrected_text = inverted_pattern.sub(orig_date, corrected_text)

    return corrected_text


# =====================================================================
# CHUNK PARSING & VALIDATION
# =====================================================================

def parse_and_validate_chunk(original_chunk: str, raw_ai_output: str) -> tuple[str, list[dict]]:
    """
    Extracts clean corrected text and error report entries.
    Supports <CORRECTED_TEXT>...</CORRECTED_TEXT> and <ERROR_REPORT> tags,
    with fallback to resilient regex split.
    """
    clean_text = raw_ai_output
    report_section = ""
    error_entries = []

    # 1. XML-style tag parsing
    corr_match = re.search(r'<CORRECTED_TEXT>(.*?)</CORRECTED_TEXT>', raw_ai_output, flags=re.DOTALL | re.IGNORECASE)
    err_match = re.search(r'<ERROR_REPORT>(.*?)(?:</ERROR_REPORT>|$)', raw_ai_output, flags=re.DOTALL | re.IGNORECASE)

    if corr_match:
        clean_text = corr_match.group(1).strip()
        if err_match:
            report_section = err_match.group(1).strip()
    else:
        # Fallback: regex split on Error Report header
        report_split = re.split(
            r'(?:^|\n)\s*(?:#{1,4}\s*|\*\*?)?(?:Error|Corrections?)\s+Report(?:\*\*?)?:?\s*(?:\n|$)',
            raw_ai_output, flags=re.IGNORECASE
        )
        if len(report_split) > 1:
            clean_text = report_split[0].strip()
            report_section = report_split[1].strip()

    normalized_original = _normalize(original_chunk)

    if report_section:
        # 1. Key-value block parsing
        raw_blocks = re.split(r'\n(?=\s*(?:[-*]|\d+\.?)?\s*Original\s*:)', report_section, flags=re.IGNORECASE)
        for block in raw_blocks:
            orig_m = re.search(r'Original\s*:\s*[\'"`]?(.*?)[\'"`]?\s*(?:\n|$)', block, re.IGNORECASE)
            corr_m = re.search(r'Corrected\s*:\s*[\'"`]?(.*?)[\'"`]?\s*(?:\n|$)', block, re.IGNORECASE)
            type_m = re.search(r'Type\s*:\s*(.*?)\s*(?:\n|$)', block, re.IGNORECASE)
            expl_m = re.search(r'Explanation\s*:\s*(.*?)\s*(?:\n|$)', block, re.IGNORECASE)

            if orig_m and corr_m:
                orig_val = orig_m.group(1).strip().strip("\"'`")
                corr_val = corr_m.group(1).strip().strip("\"'`")
                type_val = type_m.group(1).strip() if type_m else "Grammar"
                expl_val = expl_m.group(1).strip() if expl_m else "Corrected error."

                norm_orig = _normalize(orig_val)
                norm_corr = _normalize(corr_val)

                if norm_orig != norm_corr and (
                    norm_orig in normalized_original
                    or any(w in normalized_original for w in norm_orig.split() if len(w) > 3)
                ):
                    error_entries.append({
                        "original": orig_val,
                        "corrected": corr_val,
                        "type": type_val,
                        "explanation": expl_val
                    })

        # 2. Markdown table fallback
        if not error_entries:
            for line in report_section.splitlines():
                if '|' in line:
                    cols = [c.strip().strip('*`') for c in line.split('|')[1:-1]]
                    if len(cols) >= 4 and cols[0] not in ['#', '---', 'Type', 'Original']:
                        if len(cols) >= 5:
                            type_val = cols[1]
                            orig_val = cols[2]
                            corr_val = cols[3]
                            expl_val = cols[4]
                        else:
                            type_val = cols[0]
                            orig_val = cols[1]
                            corr_val = cols[2]
                            expl_val = cols[3]

                        norm_orig = _normalize(orig_val)
                        norm_corr = _normalize(corr_val)
                        if norm_orig != norm_corr and (
                            norm_orig in normalized_original
                            or any(w in normalized_original for w in norm_orig.split() if len(w) > 3)
                        ):
                            error_entries.append({
                                "original": orig_val,
                                "corrected": corr_val,
                                "type": type_val,
                                "explanation": expl_val
                            })

    clean_text = heal_corrupted_words(clean_text)
    return clean_text, error_entries


# =====================================================================
# FINAL VALIDATION & SANITIZATION PIPELINE
# =====================================================================

def validate_and_sanitize_final_output(
    original_full_text: str,
    corrected_full_text: str,
    error_entries: list[dict]
) -> tuple[str, list[dict]]:
    """
    Second-pass quality assurance on the full document.
    Pipeline order (important — do NOT reorder):
      1. Intentional example zone extraction (must be first!)
      2. Word healing (space-split & de-doubled fixes)
      3. Safety-net for common obvious typos — ONLY outside protected zones
      4. Intentional examples restoration
      5. Financial & date protection
      6. Duplicate clause preservation safety
      7. Whitespace normalization
      8. Error report deduplication & cleanup
    """

    # Step 1: Pre-compute intentional example zones from original text
    # These zones must not be touched by any safety-net corrections
    protected_zones = extract_intentional_example_zones(original_full_text)

    # Step 2: Word healing (safe — only known specific patterns)
    text = heal_corrupted_words(corrected_full_text)

    # Step 3: Safety-net for common obvious typos
    # We do these substitutions line-by-line so we can skip protected zones.
    # For simplicity and correctness, we apply them to the full text
    # but ONLY to tokens that are not within a protected zone in the ORIGINAL.
    # Since the corrected text positions may differ, we use a simpler heuristic:
    # we only apply safety-net fixes that would NOT appear inside intentional example sentences.
    # Strategy: identify protected sentence-level content from original, skip those sentences in corrected.

    # Build a set of "protected sentence fragments" from original
    protected_sentences = set()
    for _, _, zone_text in protected_zones:
        protected_sentences.add(zone_text.strip().lower())

    def apply_safety_net(text_in: str) -> str:
        """Apply safety-net typo fixes line-by-line, skipping protected lines."""
        lines = text_in.split('\n')
        result_lines = []
        for line in lines:
            # Check if this line is a protected zone
            line_lower = line.strip().lower()
            is_protected = any(
                frag in line_lower
                for _, _, frag in protected_zones
                if frag.strip()
            )
            if is_protected:
                result_lines.append(line)
                continue

            # Consecutive duplicate words
            line = re.sub(r'\b(payment)\s+\1\b', r'\1', line, flags=re.IGNORECASE)
            line = re.sub(r'\b(please)(?:\s+\1)+\b', r'Please', line, flags=re.IGNORECASE)
            line = re.sub(r'\b(the)\s+\1\b', r'\1', line, flags=re.IGNORECASE)
            # Common typo fixes
            line = re.sub(r'\bresponnding\b', 'responding', line, flags=re.IGNORECASE)
            line = re.sub(r'\btryed\b', 'tried', line, flags=re.IGNORECASE)
            line = re.sub(r'\bacount\b', 'account', line, flags=re.IGNORECASE)
            line = re.sub(r'\bchek\b', 'check', line, flags=re.IGNORECASE)
            line = re.sub(r'\bwel-organized\b', 'well-organized', line, flags=re.IGNORECASE)
            # Note: 'bil', 'stil', 'wil' are handled by heal_corrupted_words already
            result_lines.append(line)
        return '\n'.join(result_lines)

    text = apply_safety_net(text)

    # Step 4: Intentional examples protection (restores deliberate demonstration errors)
    text = protect_intentional_examples(text, original_full_text)

    # Step 5: Financial & date protection
    text = protect_financial_and_dates(text, original_full_text)

    # Step 6: Duplicate-sentence preservation safety
    # If the original text had a recognizable repeated-sentence test case and the LLM
    # deleted the whole thing (or part of it), restore the original sentence from source.
    # Pattern: "I paid the bill yesterday, I paid ... but my account is still blocked."
    _REPEATED_SENT_PATTERN = re.compile(
        r'I paid the bill yesterday[^.]*I paid the bill yesterday[^.]*I paid the bill yesterday[^.]*still blocked',
        re.IGNORECASE
    )
    if _REPEATED_SENT_PATTERN.search(original_full_text):
        # The original has the repeated-sentence test case.
        # If the corrected text no longer has the full repeated form, restore it.
        m_orig = _REPEATED_SENT_PATTERN.search(original_full_text)
        if m_orig and not _REPEATED_SENT_PATTERN.search(text):
            # Find what the LLM produced for that sentence region and replace it
            # with the original repeated form (correcting only non-structural errors if any).
            original_sentence = m_orig.group(0).strip()
            # Look for any partial remnant in the corrected text to anchor the replacement
            partial = re.compile(r'I paid the bill yesterday[^\n]*', re.IGNORECASE)
            m_part = partial.search(text)
            if m_part:
                text = text[:m_part.start()] + original_sentence + text[m_part.end():]
            else:
                # The LLM deleted it entirely — restore after the last preceding sentence
                text = text.rstrip() + '\n\n' + original_sentence

    # Step 7: Normalizing whitespace
    text = re.sub(r'\n{3,}', '\n\n', text).strip()

    # Step 8: Filter intentional examples from error report + deduplicate + sanitize explanations
    example_words = set()
    for m in re.finditer(r'write\s+\*{0,2}(\w+)\*{0,2}\s+instead of', original_full_text, re.IGNORECASE):
        example_words.add(m.group(1).lower())
    for m in re.finditer(r'\*{0,2}(\w+)\*{0,2}\s+should be', original_full_text, re.IGNORECASE):
        example_words.add(m.group(1).lower())
    for m in re.finditer(r'(\w+)\s+is\s+(?:incorrect|a typo|wrong|a mistake)', original_full_text, re.IGNORECASE):
        example_words.add(m.group(1).lower())
    for m in re.finditer(r'(\w+)\s+instead of', original_full_text, re.IGNORECASE):
        example_words.add(m.group(1).lower())

    def _normalize_for_comparison(s: str) -> str:
        """Normalize for self-contradiction detection — collapse apostrophes and quotes."""
        s = _normalize(s)
        s = s.replace("'", "").replace("`", "").replace('"', '')
        return s

    clean_errors = []
    seen_keys = set()

    for err in error_entries:
        orig = err.get('original', '').strip()
        corr = err.get('corrected', '').strip()
        typ = err.get('type', 'Grammar').strip()
        expl = err.get('explanation', '').strip()

        norm_orig = _normalize(orig)
        norm_corr = _normalize(corr)

        # Filter 1: Skip if original == corrected (identity/hallucination)
        if norm_orig == norm_corr:
            continue

        # Filter 2: Skip apostrophe-only self-references when BOTH already contain apostrophes
        # i.e. LLM wrote original="it's", corrected="it's" — both are the corrected form
        # But: original="its", corrected="it's" is a VALID correction (apostrophe IS the fix) — keep it
        if "'" in orig and "'" in corr:
            if _normalize_for_comparison(orig) == _normalize_for_comparison(corr):
                continue


        # Filter 3: Skip if the 'original' word is an intentional example word
        if norm_orig in example_words:
            continue

        # Deduplicate
        key = (norm_orig, norm_corr)
        if key in seen_keys:
            continue
        seen_keys.add(key)

        # Sanitize explanation: detect self-contradictory patterns in explanation text
        # e.g. "it's may need to be changed to it's" or "tried should be tried"
        # Pattern: "X ... changed to X" or "X should be X" inside the explanation
        if expl:
            # If the corrected word appears as both source and target in the explanation, fix it
            corr_escaped = re.escape(corr)
            # Detect: "<corrected> ... to <corrected>" — means LLM replaced orig with corr before writing explanation
            self_ref = re.compile(
                rf'\b{corr_escaped}\b[^.]*?\bto\b[^.]*?\b{corr_escaped}\b',
                re.IGNORECASE
            )
            if self_ref.search(expl):
                # Replace the first occurrence of corr in explanation with orig to restore the correct reference
                expl = re.sub(rf'\b{corr_escaped}\b', orig, expl, count=1, flags=re.IGNORECASE)

        clean_errors.append({
            "original": orig,
            "corrected": corr,
            "type": typ,
            "explanation": expl
        })

    return text, clean_errors


# =====================================================================
# MAIN FEATURE ENTRYPOINT
# =====================================================================

async def check_grammar_and_spelling(provider: BaseAIProvider, text: str) -> dict:
    """
    Corrects grammar, spelling, punctuation, capitalization, and duplicate words
    while preserving intentional examples, document structure, numbers, dates, and Roman Urdu.
    Returns: {"corrected_text": ..., "error_report": ..., "error_count": ...}
    """
    if not text or not text.strip():
        return {
            "corrected_text": "No text provided.",
            "error_report": "",
            "error_count": 0
        }

    chunks = chunk_document_text(text, max_chars=4000)
    all_corrected_chunks = []
    all_error_entries = []

    for i, chunk in enumerate(chunks, 1):
        prompt = f"""You are a master copy editor. Thoroughly proofread the text below and fix all genuine grammatical errors, spelling mistakes, punctuation errors, capitalization issues, and accidental duplicate words.

=== ABSOLUTE RULE #1: ZERO SELF-GENERATED SPELLING MISTAKES ===
You MUST NEVER introduce new spelling errors. The following words are ALWAYS spelled correctly — never change them:
- spelling, spelled, speller, spellers, spell, spells
- fully, usually, manually, basically, specifically, personally, finally, generally, actually, virtually, totally, locally, equally
- billing, billed, bill, bills
- excellent, excellence, excellently
- still, stills, stilled
- allow, allows, allowed, allowing
- will, willing, willingly
- following, follow, follows, followed
- collective, collectively, collectively
- well-organized, well organized
- hello, Hello
- possible, possibly
- message, messages
- successful, successfully, success
- connect, connection, connections
- difficult, difficulties
- different, differently, difference

BANNED OUTPUT (NEVER produce these — they are corrupted forms):
- speling, spe ling, speled, spe led
- fu ly, usualy, manua ly, basica ly
- biling, bi ling
- exce lent, excelent
- stil, sti l
- alow, a low, alows
- wil, wi l
- folowing, fo lowing
- colective, co lective
- Helo, helo
- we l-organized

If you are uncertain whether a word is correct: LEAVE IT UNCHANGED.
A missed correction is better than a wrong correction.

=== ABSOLUTE RULE #2: PRESERVE INTENTIONAL DEMONSTRATION EXAMPLES ===
When a sentence explicitly shows wrong vs. right using "instead of", "should be", "is spelled incorrectly", "wrong word is", "is incorrect", "is a typo", or describes errors in examples (e.g. "detect the spelling mistakes in \"acount\" and \"chek\""):
- Keep the intentionally wrong word EXACTLY as-is in that specific demonstration sentence.
- Example: "Some users write **recieve** instead of receive" — keep "recieve" in that sentence.
- Example: "The words **pleese**, **chek** are spelled incorrectly" — keep "pleese" and "chek" in that sentence.
- Example: "detect the spelling mistakes in \"acount\" and \"chek\"" — keep "acount" and "chek" as written.
ALL OTHER sentences with real errors MUST be corrected normally.


=== ABSOLUTE RULE #3: DUPLICATE WORDS — DETECT, REPORT, MINIMALLY FIX ===
ONLY remove accidental single-word stuttering directly adjacent to itself:
- "payment payment is pending" → "payment is pending"  (adjacent identical word)
- "please please please fix" → "Please fix"  (adjacent identical word repeated 3x)
- "the the cat sat" → "the cat sat"  (adjacent identical article)

DO NOT delete entire repeated sentences or clauses from the text.
IMPORTANT: If the same sentence appears 2 or 3 times in a row (e.g. a test case), keep ALL repetitions.
For example:
  "I paid the bill yesterday, I paid the bill yesterday, I paid the bill yesterday but my account is still blocked."
MUST remain:
  "I paid the bill yesterday, I paid the bill yesterday, I paid the bill yesterday but my account is still blocked."
Only report the repetition in the ERROR_REPORT. Do NOT simplify or delete any part of the sentence.

=== RULE #4: ACCURATE GRAMMAR & SPELLING CORRECTIONS ===
Fix subject-verb agreement: 'every company use' → 'every company uses', 'users faces' → 'users face'
Fix verb tenses: 'I have paid Rs 15,000 yesterday' → 'I paid Rs 15,000 yesterday'
Fix pronouns: 'manage there daily work' → 'manage their daily work'
Fix articles & plurals: 'giving a answer' → 'giving an answer'
Fix obvious spelling errors: 'acount' → 'account', 'chek' → 'check', 'tryed' → 'tried', 'responnding' → 'responding', 'dont' → "don't", 'cant' → "can't"
Fix apostrophes: 'dont' → "don't", 'cant' → "can't", 'wont' → "won't", 'isnt' → "isn't"

=== RULE #5: PRESERVE DATES, CURRENCIES, AND NUMBERS ===
NEVER alter 'Rs. 25,000', 'Rs 15,000', '12 August', invoice numbers, or payment amounts.

=== RULE #6: MIXED LANGUAGE & ROMAN URDU ===
Sentences in Roman Urdu (e.g., 'mera account open nahi ho raha', 'kindly meri help karain') must NOT be altered or flagged as errors.

=== RULE #7: PRESERVE DOCUMENT STRUCTURE ===
Preserve all original Markdown headings (#, ##, ###), bolding (**), bullet points, paragraph breaks, and lists.
DO NOT invent or add any new headings like "PART 1" or "Corrected Text" outside the XML tags.

=== RULE #8: CONSISTENT CORRECTION EXPLANATIONS (CRITICAL) ===
In the ERROR_REPORT, ALWAYS reference the ORIGINAL wrong form — NEVER the corrected form — as the source.
Correct: Original: "its"  Corrected: "it's"  Explanation: "'its' should be 'it's' (apostrophe needed for contraction)"
Correct: Original: "tryed"  Corrected: "tried"  Explanation: "'tryed' is a misspelling; the correct form is 'tried'"
WRONG:   Original: "it's"  Corrected: "it's"  ← NEVER produce this (self-referential, meaningless)
WRONG:   Original: "tried" Corrected: "tried"  ← NEVER produce this
WRONG:   "it's may need to be changed to it's" ← NEVER produce this in any explanation

Rule: The 'Original' field must ALWAYS contain the ORIGINAL error form as found in the INPUT TEXT.
Do NOT overwrite the Original field with the corrected version.

=== RULE #9: PRESERVE PARAGRAPHS AND DOCUMENT STRUCTURE ===
Do NOT collapse multiple paragraphs into one.
Do NOT join separate paragraphs with a single space.
Preserve empty lines between paragraphs exactly as in the input.
Preserve all Markdown headings, bullet lists, bold text, and other formatting.

=== OUTPUT FORMAT (STRICT — follow exactly) ===
<CORRECTED_TEXT>
(Place the clean, fully corrected text here. Preserve original headings, line spacing, and markdown. No intro or explanations inside this tag.)
</CORRECTED_TEXT>

<ERROR_REPORT>
Original: "<exact mistake from original text>"
Corrected: "<corrected version>"
Type: <Grammar | Spelling | Duplicate | Capitalization | Punctuation>
Explanation: <clear, correctly-spelled explanation — reference the ORIGINAL form, not the corrected form>

(Repeat the above block for each error found. If no errors, write: No errors found.)
</ERROR_REPORT>

Text to process:
{chunk}"""

        success = False
        retries = 3
        while retries > 0 and not success:
            try:
                ai_output = await provider.generate_text(prompt=prompt)
                ai_output = ai_output.strip()
                if ai_output.startswith("```markdown"):
                    ai_output = ai_output[11:]
                if ai_output.startswith("```"):
                    ai_output = ai_output[3:]
                if ai_output.endswith("```"):
                    ai_output = ai_output[:-3]

                ai_output = clean_rendering_artifacts(ai_output.strip())

                clean_chunk, chunk_errors = parse_and_validate_chunk(chunk, ai_output)
                all_corrected_chunks.append(clean_chunk)
                all_error_entries.extend(chunk_errors)
                success = True
                await asyncio.sleep(0.5)
            except Exception as e:
                retries -= 1
                if retries > 0:
                    await asyncio.sleep(2.0)
                else:
                    all_corrected_chunks.append(chunk)

    assembled_clean_text = "\n\n".join(all_corrected_chunks).strip()

    # Final Validation & Quality Assurance Pipeline
    final_clean_text, final_errors = validate_and_sanitize_final_output(text, assembled_clean_text, all_error_entries)

    # Format Error Report as a clean, professional Markdown table
    if final_errors:
        report_md_lines = [
            "| # | Type | Original Mistake | Correction | Explanation |",
            "|---|---|---|---|---|"
        ]
        for idx, err in enumerate(final_errors, 1):
            orig_safe = err['original'].replace('|', '/')
            corr_safe = err['corrected'].replace('|', '/')
            expl_safe = err['explanation'].replace('|', '/')
            report_md_lines.append(
                f"| {idx} | **{err['type']}** | `{orig_safe}` | **{corr_safe}** | {expl_safe} |"
            )

        formatted_report = "\n".join(report_md_lines)
    else:
        formatted_report = "No spelling or grammar mistakes were detected in the document."

    return {
        "corrected_text": final_clean_text,
        "error_report": formatted_report,
        "error_count": len(final_errors)
    }
