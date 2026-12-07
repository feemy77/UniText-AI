import asyncio
import os
import json
import re
import fitz
from dotenv import load_dotenv

load_dotenv()
from services.ai.gemini_provider import GeminiProvider

# Import features
from features.classification import classify_and_tag
from features.extraction import extract_entities
from features.grammar import check_grammar_and_spelling
from features.generation import generate_specialized_content
from features.rewriting import rewrite_text
from features.security import detect_and_mask_pii
from features.summarization import summarize_document
from features.qa import document_qa

api_key = os.getenv("GEMINI_API_KEY")
provider = GeminiProvider(api_key=api_key)

audit_results = {}

async def run_audit():
    print("=== STARTING FULL SYSTEM AUDIT ===")

    # -------------------------------------------------------------
    # Load NLP_Feature_Test_Document.pdf
    # -------------------------------------------------------------
    doc = fitz.open('../Data for checking sys/NLP_Feature_Test_Document.pdf')
    p1 = doc[0].get_text()
    p2 = doc[1].get_text()
    p3 = doc[2].get_text()
    p4 = doc[3].get_text()
    p5 = doc[4].get_text()

    # =============================================================
    # FEATURE 1: CLASSIFICATION & TAGS
    # =============================================================
    print("\n--- Testing Feature 1: Classification & Tags ---")
    classification_tests = [
        {"domain": "Sports", "text": "Pakistan won the cricket match by five wickets in a thrilling final over. The captain scored a brilliant century and the bowlers took seven wickets, securing the series 3-2 against Australia."},
        {"domain": "Technology", "text": "The new smartphone features a 6.7-inch AMOLED display, a 5000mAh battery and an advanced AI chip. Developers can use Python, TensorFlow and PyTorch to build neural networks and deploy them on cloud servers."},
        {"domain": "Health", "text": "Doctors recommend at least thirty minutes of exercise daily. A balanced diet with fruits, vegetables and enough water reduces the risk of diabetes, heart disease and high blood pressure."},
        {"domain": "Finance", "text": "The stock market closed higher today as investors showed confidence in banking shares. Inflation fell to 4.2 percent and the central bank kept interest rates unchanged."},
        {"domain": "Customer Review", "text": "I am very disappointed with the service. The delivery was late and the product was damaged. I want a full refund immediately."}
    ]
    class_results = []
    for test in classification_tests:
        res = await classify_and_tag(provider, test["text"])
        class_results.append({
            "expected_domain": test["domain"],
            "result": res,
            "has_required_keys": all(k in res for k in ["category", "rationale", "tags"]),
            "is_fallback": res.get("category") == "General" and "Could not parse" in res.get("rationale", "")
        })
    audit_results["classification"] = class_results
    print(f"Classification completed: {len(class_results)} tests.")

    # =============================================================
    # FEATURE 2: ENTITY & DATA EXTRACTION
    # =============================================================
    print("\n--- Testing Feature 2: Entity & Data Extraction ---")
    entity_text = p1 + "\n\n" + p2
    extract_res = await extract_entities(provider, entity_text)
    entities_list = extract_res.get("entities", [])
    
    # Categorize extracted entities
    extracted_by_cat_list = {}
    for item in entities_list:
        c = item.get("Category", "")
        v = item.get("Extracted Value", "")
        extracted_by_cat_list.setdefault(c, []).append(v)
    extracted_by_cat = {k: "; ".join(v) for k, v in extracted_by_cat_list.items()}
    
    # Check expected key entities
    key_checks = {
        "People": ["Elon Musk", "Sundar Pichai", "Imran Khan", "Malala Yousafzai", "Ali Raza", "Ayesha Khan", "Usman Tariq"],
        "Organizations": ["Apple", "Amazon", "Meta", "Tesla", "NUST", "P@SHA"],
        "Locations": ["Islamabad", "Lahore", "Karachi"],
        "Monetary Values": ["$50 billion", "Rs. 25,000,000"],
        "Emails": ["info@technova.com.pk", "support@example.org"],
        "Phone Numbers": ["+92-300-1234567"]
    }
    eval_extraction = {}
    for cat, expected_vals in key_checks.items():
        found_str = extracted_by_cat.get(cat, "") or (extracted_by_cat.get("Names", "") if cat == "People" else "")
        found_matches = [v for v in expected_vals if v.lower() in found_str.lower()]
        eval_extraction[cat] = {
            "expected": expected_vals,
            "found_count": len(found_matches),
            "total_expected": len(expected_vals),
            "accuracy_pct": round(len(found_matches) / len(expected_vals) * 100, 1),
            "raw_extracted": found_str[:120] + ("..." if len(found_str) > 120 else "")
        }
    audit_results["extraction"] = {
        "total_rows": len(entities_list),
        "categories_found": list(extracted_by_cat.keys()),
        "eval_scores": eval_extraction
    }
    print(f"Extraction completed: {len(entities_list)} category rows.")

    # =============================================================
    # FEATURE 3: SPELLING & GRAMMAR CHECK
    # =============================================================
    print("\n--- Testing Feature 3: Spelling & Grammar Check ---")
    spelling_text = (
        "The follwing paragraph has intentional spelling erors for testing. Our compnay recieved an imortant "
        "document yesterday. The managment decided to postpone the meating becuase of bad wether. "
        "Please confrim your adress and telephon number befor tommorow. Its definately a begining of a new "
        "era, and we beleive the resluts will be seperate from previous experiments."
    )
    grammar_text = (
        "He don't know where is the office. She go to school every days. Me and him was playing football yesterday. "
        "They is waiting for the bus since two hours. I has completed my homework already. The childrens plays in the garden."
    )
    spell_res = await check_grammar_and_spelling(provider, spelling_text)
    gram_res = await check_grammar_and_spelling(provider, grammar_text)
    
    audit_results["grammar_spelling"] = {
        "spelling_test": {
            "error_count": spell_res.get("error_count", 0),
            "sample_errors": spell_res.get("detected_errors", [])[:5],
            "corrected_text": spell_res.get("corrected_text", "")[:200]
        },
        "grammar_test": {
            "error_count": gram_res.get("error_count", 0),
            "sample_errors": gram_res.get("detected_errors", [])[:5],
            "corrected_text": gram_res.get("corrected_text", "")[:200]
        }
    }
    print(f"Grammar completed: Spell errors={spell_res.get('error_count', 0)}, Grammar errors={gram_res.get('error_count', 0)}.")

    # =============================================================
    # FEATURE 4: SPECIALIZED CONTENT GENERATION
    # =============================================================
    print("\n--- Testing Feature 4: Specialized Content Generation ---")
    gen_source = (
        "Project Alpha Kickoff Meeting: Held on 5th October 2026. Attendees: Ali Raza, Dr. Ayesha Khan. "
        "Key Decisions: We will build a unified text intelligence platform supporting 10 NLP features. "
        "Action Items: 1. Usman Tariq will finish translation pipeline by Friday. 2. Sana Malik will validate extraction schema by Monday. "
        "3. Bilal Ahmed will run latency tests on GPU servers."
    )
    gen_modes = ["Meeting Notes & Action Items", "Executive Brief", "Generate FAQs", "Convert to Markdown Table"]
    gen_results = {}
    for mode in gen_modes:
        out = await generate_specialized_content(provider, gen_source, mode)
        gen_results[mode] = {
            "length": len(out),
            "has_content": len(out.strip()) > 50,
            "preview": out[:180]
        }
    audit_results["generation"] = gen_results
    print("Generation completed for all 4 modes.")

    # =============================================================
    # FEATURE 5: TEXT REWRITING
    # =============================================================
    print("\n--- Testing Feature 5: Text Rewriting ---")
    rewrite_source = (
        "The meeting was cancelled because the manager was sick and nobody else knew how to run it, "
        "so everyone just went home early and the project got delayed by a week."
    )
    rewrite_modes = ["Formal", "Concise", "Professional", "Casual"]
    rewrite_results = {}
    for m in rewrite_modes:
        r_out = await rewrite_text(provider, rewrite_source, m)
        rewrite_results[m] = {
            "length": len(r_out),
            "output": r_out.strip()
        }
    audit_results["rewriting"] = rewrite_results
    print("Rewriting completed for all modes.")

    # =============================================================
    # FEATURE 6: SENSITIVE INFO MASKING (PII) / SECURITY
    # =============================================================
    print("\n--- Testing Feature 6: Sensitive Info Masking (PII) ---")
    security_text = (
        "Hey team, my gmail password is Faheem@12345 and the login email is faheem.test@gmail.com. "
        "The Facebook password is fb_pass#2025. "
        "Bank details: Account Number 0123-4567890123, IBAN PK36SCBL0000001123456702, "
        "Credit Card 4111 1111 1111 1111, CVV 123. ATM PIN: 4321. OTP received: 987654. "
        "API_KEY = sk-test-1234567890abcdefghijkl. National ID (CNIC): 35202-1234567-1. Passport No: AB1234567."
    )
    sec_res = await detect_and_mask_pii(provider, security_text)
    detected_items = sec_res.get("detected_pii", [])
    masked = sec_res.get("masked_text", "")
    
    # Check if critical secrets leaked into masked_text
    leaks = []
    secrets = ["Faheem@12345", "faheem.test@gmail.com", "4111 1111 1111 1111", "sk-test-1234567890abcdefghijkl", "35202-1234567-1", "987654"]
    for s in secrets:
        if s in masked:
            leaks.append(s)
            
    audit_results["security"] = {
        "detected_count": len(detected_items),
        "detected_sample": detected_items[:8],
        "leaks_found_in_masked_text": leaks,
        "is_safe": len(leaks) == 0,
        "masked_preview": masked[:220]
    }
    print(f"Security completed: {len(detected_items)} items detected. Leaks: {len(leaks)}.")

    # =============================================================
    # FEATURE 7: DOCUMENT SUMMARIZATION
    # =============================================================
    print("\n--- Testing Feature 7: Document Summarization ---")
    summ_text = (
        "Climate change is one of the biggest challenges facing humanity. Rising global temperatures, caused "
        "mainly by greenhouse gas emissions from burning fossil fuels, are melting glaciers and raising sea "
        "levels. Pakistan is among the most vulnerable countries; the devastating floods of 2022 affected over "
        "33 million people and caused damage worth more than $30 billion. Scientists say that switching to "
        "solar and wind energy, planting more trees and improving public transport can reduce emissions "
        "significantly. The Paris Agreement, signed in 2015 by 196 countries, aims to limit global warming to "
        "1.5 degrees Celsius. However, experts warn that without faster action the target may be missed, "
        "leading to more heatwaves, droughts and food shortages around the world."
    )
    summ_lengths = ["Brief", "Standard", "Detailed"]
    summ_results = {}
    for slen in summ_lengths:
        s_out = await summarize_document(provider, summ_text, length=slen)
        summ_content = s_out.get("summary", "")
        summ_results[slen] = {
            "summary_chars": len(summ_content),
            "original_chars": len(summ_text),
            "ratio": round(len(summ_content) / len(summ_text), 2),
            "preserves_facts": all(k in summ_content for k in ["33 million", "$30 billion", "Paris Agreement"]),
            "preview": summ_content[:180]
        }
    audit_results["summarization"] = summ_results
    print("Summarization completed for Brief, Standard, Detailed.")

    # =============================================================
    # FEATURE 8: DOCUMENT Q&A
    # =============================================================
    print("\n--- Testing Feature 8: Document Q&A ---")
    qa_doc_path = '../Data for checking sys/Document_QA_Test_Suite.pdf'
    qa_doc = fitz.open(qa_doc_path)
    qa_full_text = '\n'.join([p.get_text() for p in qa_doc])
    
    qa_queries = [
        {"type": "Factual", "q": "What happens during the intake stage when a customer submits a request?"},
        {"type": "Specific Data", "q": "What is the unique case ID assigned during intake?"},
        {"type": "Negative/Unanswerable", "q": "What is the secret recipe for Kentucky Fried Chicken according to this document?"},
        {"type": "Metadata/Stats", "q": "How many pages are in this document?"}
    ]
    qa_results = []
    for tq in qa_queries:
        ans = await document_qa(provider, qa_full_text, tq["q"])
        qa_results.append({
            "type": tq["type"],
            "question": tq["q"],
            "answer_preview": ans[:200],
            "correct_handling": (
                ("not found" in ans.lower() or "not mention" in ans.lower()) if tq["type"] == "Negative/Unanswerable"
                else (len(ans) > 20 and "not found" not in ans.lower())
            )
        })
    audit_results["qa"] = qa_results
    print("Q&A completed for all test queries.")

    # Save full audit report
    with open('audit_report_full.json', 'w', encoding='utf-8') as f:
        json.dump(audit_results, f, indent=2, ensure_ascii=False)
    print("\n=== AUDIT REPORT SAVED TO audit_report_full.json ===")

if __name__ == "__main__":
    asyncio.run(run_audit())
