"""One-click sample document presets and language direction helpers."""

RTL_LANGS = {
    "urdu", "ur", "arabic", "ar", "persian", "fa",
    "hebrew", "he", "pashto", "ps", "sindhi", "sd"
}


def is_rtl_content(text: str, target_lang: str | None = None) -> bool:
    """Detect whether text or target language requires Right-to-Left (RTL) layout."""
    if target_lang and target_lang.strip().lower() in RTL_LANGS:
        return True
    if not text:
        return False
    return any(
        "\u0600" <= c <= "\u06FF"
        or "\u0750" <= c <= "\u077F"
        or "\u0590" <= c <= "\u05FF"
        or "\u08A0" <= c <= "\u08FF"
        for c in text[:2500]
    )


SAMPLE_PRESETS = {
    "Sample Report": {
        "label": "📊 Sample Report",
        "filename": "Q3_Cloud_Operations_Report.md",
        "description": "Quarterly enterprise AI & cloud operations report with metrics, tables, and action items.",
        "text": """# Q3 2026 Enterprise Cloud & AI Operations Report

**Prepared by:** Ayesha Siddiqui, VP of Platform Engineering  
**Organization:** Apex Horizon Technologies (Islamabad & Dubai)  
**Date:** October 15, 2026  
**Confidentiality:** Internal Executive Review  

## Executive Summary
During Q3 2026, Apex Horizon Technologies migrated 84% of core analytics workloads to our hybrid cloud cluster, reducing average API latency from 420ms to 135ms and cutting monthly infrastructure spend by $18,400. Customer adoption of the automated document intelligence pipeline grew by 47% quarter-over-quarter, processing over 1.2 million pages with 99.4% uptime.

## Key Performance Metrics
| Department | Q2 Latency | Q3 Latency | Monthly Cost | SLA Uptime |
| :--- | :--- | :--- | :--- | :--- |
| Document AI | 410ms | 128ms | $14,200 | 99.6% |
| Data Warehouse | 530ms | 165ms | $22,800 | 99.3% |
| Customer Portal | 320ms | 112ms | $9,500 | 99.5% |

## Action Items for Q4 2026
- **Bilal Tariq (Security Lead):** Complete SOC-2 Type II audit readiness review by November 10, 2026.
- **Sana Mahmood (ML Ops):** Deploy quantized Gemini inference caching to reduce token costs by an additional 22%.
- **Omar Farooq (DevOps):** Roll out multi-region failover across eu-central-1 and me-south-1 before December 1, 2026.
""",
    },
    "Sample Invoice / Bill": {
        "label": "🧾 Sample Invoice / Bill",
        "filename": "Nayatel_Enterprise_Invoice_Oct2026.md",
        "description": "Structured telecom & fiber utility bill with account metadata and itemized charges.",
        "text": """# NAYATEL (PVT) LTD — TAX INVOICE & UTILITY BILL

**Bill No:** NYT-2026-884920  
**Account ID:** 4491028  
**Customer Name:** Lads Technology Solutions  
**Billing Address:** Office 14, Blue Area, Jinnah Avenue, Islamabad  
**Issue Date:** October 05, 2026  
**Due Date:** October 20, 2026  
**Total Amount Due:** PKR 24,850  

## Service Breakdown
| Service Description | Plan / Speed | Period | Amount (PKR) |
| :--- | :--- | :--- | :--- |
| Dedicated Fiber Internet | 150 Mbps Symmetrical | Oct 01 – Oct 31, 2026 | 16,500 |
| Static IPv4 Address Block | /29 (5 Usable IPs) | Oct 01 – Oct 31, 2026 | 3,000 |
| Cloud SIP Trunk (4 Channels) | Enterprise Voice | Oct 01 – Oct 31, 2026 | 2,500 |
| Advance Income Tax & GST (12.8%) | Regulatory Taxes | Oct 2026 | 2,850 |

**Payment Instructions:**  
Please pay PKR 24,850 on or before October 20, 2026 via Raast, IBFT, or Nayatel Pay. Late payments incur a 5% surcharge. For billing inquiries, contact billing@nayatel.pk or call +92-51-111-114-444.
""",
    },
    "Sample Text with PII & Grammar": {
        "label": "🛡️ Sample PII & Grammar",
        "filename": "Customer_Onboarding_Memo_Draft.txt",
        "description": "Draft memo with sensitive PII (CNIC, phone, email, password) and intentional grammar issues.",
        "text": """Subject: Urgent Customer Onboarding & Account Verification

Dear Team,

Please review the new client details which was submitted yesterday morning by our Lahore branch. The client, Mr. Hamza Raza, have requested immediate activation of there enterprise portal account. However, several documentations is still pending and needs to be verify before Friday.

Here is the confidential customer record for manual verification:
- Full Name: Hamza Raza
- CNIC Number: 35202-4819203-7
- Personal Email: hamza.raza.pk@gmail.com
- Mobile Number: +92 300 4589123
- Temporary Portal Password: Pass@2026!Secure
- Office Address: House 42-B, Gulberg III, Lahore

Also, kindly note that our finance department have not recieve the signed agreement yet. If any discrepancies is found in the above information, please inform to me immediately so we can fixed it before the audit meeting.

Regards,
Zainab Malik
Senior Operations Coordinator
""",
    },
}
