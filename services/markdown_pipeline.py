import re

_PAGE_MARKER_LINE = re.compile(r'^-{2,}\s*Page\s+\d+\s*-{2,}$', re.IGNORECASE)

def convert_to_markdown(raw_text: str, filename: str = "document.pdf") -> str:
    """
    Raw extracted text ko clean, structured Markdown (.md) format mein convert karta hai
    taake LLM usay behtareen tarike se samajh sakay.
    """
    if not raw_text:
        return ""
        
    lines = raw_text.splitlines()
    markdown_lines = []
    
    for line in lines:
        cleaned_line = line.strip()
        if not cleaned_line:
            # Preserve blank line for paragraph separation if previous wasn't blank
            if markdown_lines and markdown_lines[-1] != "":
                markdown_lines.append("")
            continue
            
        # DOCX/PDF Table preservation: Markdown tables aur separator rows (`|---`)
        # ko humesha safe rakho taake unki formatting na tootay.
        if cleaned_line.startswith("|") and cleaned_line.endswith("|"):
            markdown_lines.append(cleaned_line)
            continue
            
        # Image / Graph preservation: Markdown images ko as-is safe rakho
        if cleaned_line.startswith("![") and "]" in cleaned_line:
            markdown_lines.append(f"\n{cleaned_line}\n")
            continue
            
        # Q&A-specific fix: page marker lines ko as-is rakho
        if _PAGE_MARKER_LINE.match(cleaned_line):
            markdown_lines.append(f"\n{cleaned_line}\n")
            continue
            
        # Headings ko safe rakho (agar already # se shuru ho rahi hain)
        if cleaned_line.startswith("#"):
            markdown_lines.append(f"\n{cleaned_line}\n")
            continue
            
        # Capitalized short lines ko Heading bana do
        if len(cleaned_line) < 60 and cleaned_line.isupper():
            markdown_lines.append(f"\n### {cleaned_line.title()}\n")
            
        # Bullet points ko format karo (real bullet dot • preserve karein)
        elif cleaned_line.startswith(("-", "*", "•")):
            bullet_body = cleaned_line.lstrip('-*• ').strip()
            markdown_lines.append(f"• {bullet_body}")
            
        # Normal text paragraph
        else:
            markdown_lines.append(cleaned_line)
            
    return "\n".join(markdown_lines).strip()