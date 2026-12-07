(() => {
  "use strict";

  const RTL_LANGS = new Set(["urdu", "ur", "arabic", "ar", "persian", "fa", "hebrew", "he", "pashto", "ps", "sindhi", "sd"]);

  const PRESETS = {
    report: {
      filename: "Q3_Cloud_Operations_Report.md",
      pages: 1,
      text: `# Q3 2026 Enterprise Cloud & AI Operations Report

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
- **Omar Farooq (DevOps):** Roll out multi-region failover across eu-central-1 and me-south-1 before December 1, 2026.`,
    },
    invoice: {
      filename: "Nayatel_Enterprise_Invoice_Oct2026.md",
      pages: 1,
      text: `# NAYATEL (PVT) LTD — TAX INVOICE & UTILITY BILL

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
| Dedicated Fiber Internet | 150 Mbps Symmetrical | Oct 01 - Oct 31, 2026 | 16,500 |
| Static IPv4 Address Block | /29 (5 Usable IPs) | Oct 01 - Oct 31, 2026 | 3,000 |
| Cloud SIP Trunk (4 Channels) | Enterprise Voice | Oct 01 - Oct 31, 2026 | 2,500 |
| Advance Income Tax & GST (12.8%) | Regulatory Taxes | Oct 2026 | 2,850 |

**Payment Instructions:**  
Please pay PKR 24,850 on or before October 20, 2026 via Raast, IBFT, or Nayatel Pay. Late payments incur a 5% surcharge. For billing inquiries, contact billing@nayatel.pk or call +92-51-111-114-444.`,
    },
    pii: {
      filename: "Customer_Onboarding_Memo_Draft.txt",
      pages: 1,
      text: `Subject: Urgent Customer Onboarding & Account Verification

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
Senior Operations Coordinator`,
    },
  };

  const TOOLS = {
    overview: { title: "Overview", group: "Workspace", icon: "layout-grid", desc: "All 9 AI document & text intelligence tools." },
    summarize: { title: "Document Summarization", group: "Transform", icon: "file-text", desc: "Condense long reports or articles into Brief, Standard, or Detailed summaries." },
    rewrite: { title: "Text Rewriting & Tone", group: "Transform", icon: "pen-line", desc: "Paraphrase or adapt tone (Formal, Casual, Professional, Simplify, Expand, Shorten)." },
    translate: { title: "Translation (RTL / LTR)", group: "Transform", icon: "languages", desc: "Translate documents into Urdu, Arabic, English, Spanish, French & more with automatic RTL layout." },
    generate: { title: "Specialized Content Generation", group: "Transform", icon: "zap", desc: "Turn raw text into Meeting Notes, Executive Briefs, FAQs, or Markdown Tables." },
    qa: { title: "Document Q&A", group: "Analyze & Extract", icon: "message-square-quote", desc: "Ask questions strictly grounded in the uploaded or pasted document." },
    extract: { title: "Entity & Data Extraction", group: "Analyze & Extract", icon: "scan-search", desc: "Extract people, organizations, dates, amounts, emails, and phones into a structured table." },
    classify: { title: "Document Classification & Tags", group: "Analyze & Extract", icon: "tags", desc: "Identify category, document type, confidence, confidentiality, tags, and rationale." },
    "mask-pii": { title: "Sensitive Info Masking (PII)", group: "Protect & Polish", icon: "shield-check", desc: "Detect and redact CNICs, phone numbers, emails, and passwords with [REDACTED]." },
    grammar: { title: "Spelling & Grammar Check", group: "Protect & Polish", icon: "spell-check", desc: "Fix spelling & grammar mistakes with a detailed error report." },
  };

  const state = {
    activeView: "overview",
    filename: "pasted_document.txt",
    totalPages: 1,
    loading: false,
    error: null,
    options: {
      summarizeLength: "Standard",
      rewriteMode: "Rewrite",
      translateLang: "Urdu",
      translateCustom: "",
      generateMode: "Meeting Notes & Action Items",
      qaQuestion: "",
      extractFilter: "ALL",
      grammarTab: "corrected",
    },
    results: {}, // Isolated per-tool result state
  };

  // DOM References
  const textarea = document.getElementById("doc-textarea");
  const outputPane = document.getElementById("output-pane");
  const statChars = document.getElementById("stat-chars");
  const statWords = document.getElementById("stat-words");
  const statPages = document.getElementById("stat-pages");
  const loadedFileBadge = document.getElementById("loaded-file-badge");
  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("file-input");

  // Helpers
  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function isRtlText(text, targetLang = "") {
    if (targetLang && RTL_LANGS.has(targetLang.trim().toLowerCase())) return true;
    if (!text) return false;
    return /[\u0600-\u06FF\u0750-\u077F\u0590-\u05FF\u08A0-\u08FF]/.test(text.slice(0, 2500));
  }

  function showToast(msg) {
    const container = document.getElementById("toast-container");
    const el = document.createElement("div");
    el.className = "toast";
    el.textContent = msg;
    container.appendChild(el);
    setTimeout(() => el.remove(), 2600);
  }

  function getDocText() {
    return textarea.value.trim();
  }

  function getBaseName() {
    const fn = state.filename || "document";
    return fn.replace(/\.[^/.]+$/, "");
  }

  function updateInputStats() {
    const val = textarea.value;
    const trimmed = val.trim();
    statChars.textContent = val.length.toLocaleString();
    statWords.textContent = trimmed ? trimmed.split(/\s+/).length.toLocaleString() : "0";
    statPages.textContent = String(state.totalPages || 1);
  }

  function setLoadedBadge(name) {
    if (name && name !== "pasted_document.txt") {
      loadedFileBadge.textContent = name;
      loadedFileBadge.classList.remove("hidden");
    } else {
      loadedFileBadge.classList.add("hidden");
    }
  }

  function renderMarkdownHtml(mdText) {
    if (!mdText) return "";
    if (window.marked) {
      return window.marked.parse(mdText, { breaks: true, gfm: true });
    }
    return `<pre>${escapeHtml(mdText)}</pre>`;
  }

  async function copyToClipboard(text, label = "Copied to clipboard!") {
    try {
      await navigator.clipboard.writeText(text || "");
      showToast(label);
    } catch {
      showToast("Clipboard permission denied.");
    }
  }

  function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  function downloadCsv(rows, filename) {
    if (!rows || !rows.length) return;
    const headers = [...new Set(rows.flatMap((r) => Object.keys(r)))];
    const csvLines = [
      headers.map((h) => `"${String(h).replace(/"/g, '""')}"`).join(","),
      ...rows.map((r) =>
        headers.map((h) => `"${String(r[h] ?? "").replace(/"/g, '""')}"`).join(",")
      ),
    ];
    const bom = "\uFEFF" + csvLines.join("\r\n");
    downloadBlob(new Blob([bom], { type: "text/csv;charset=utf-8;" }), filename);
    showToast(`Downloaded ${filename}`);
  }

  async function exportDocx(text, filename, targetLang = null) {
    try {
      const resp = await fetch("/local/export-docx", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, filename, target_lang: targetLang }),
      });
      if (!resp.ok) throw new Error("DOCX export failed.");
      const blob = await resp.blob();
      downloadBlob(blob, `${filename}.docx`);
      showToast(`Downloaded ${filename}.docx`);
    } catch (err) {
      showToast(err.message);
    }
  }

  async function exportPdf(text, filename, targetLang = null) {
    try {
      const resp = await fetch("/local/export-pdf", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, filename, target_lang: targetLang }),
      });
      if (resp.ok) {
        const blob = await resp.blob();
        downloadBlob(blob, `${filename}.pdf`);
        showToast(`Downloaded ${filename}.pdf`);
        return;
      }
      // Clean fallback if wkhtmltopdf is not installed: Print-ready PDF dialog
      const rtl = isRtlText(text, targetLang);
      const win = window.open("", "_blank");
      if (!win) {
        showToast("Allow popups to print/save PDF.");
        return;
      }
      win.document.write(`<!DOCTYPE html><html dir="${rtl ? "rtl" : "ltr"}"><head><meta charset="utf-8"><title>${escapeHtml(filename)}</title>
        <style>body{font-family:'Segoe UI',Tahoma,sans-serif;padding:32px;line-height:1.7;color:#111;direction:${rtl ? "rtl" : "ltr"};}
        table{border-collapse:collapse;width:100%;margin:14px 0;}th,td{border:1px solid #888;padding:8px 10px;text-align:${rtl ? "right" : "left"};}th{background:#f1f5f9;}</style>
        </head><body>${renderMarkdownHtml(text)}</body></html>`);
      win.document.close();
      win.focus();
      win.print();
    } catch (err) {
      showToast(`PDF error: ${err.message}`);
    }
  }

  // Dedicated API Runner (1 tool = 1 endpoint = 1 isolated result slot)
  async function runFeatureApi(toolId, endpoint, payload, transformFn = (d) => d) {
    if (!getDocText()) {
      state.error = "Please enter, paste, or upload a document in the left panel first.";
      renderOutputPane();
      return;
    }
    state.loading = true;
    state.error = null;
    renderOutputPane();

    try {
      const resp = await fetch(`/api/${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await resp.json();
      if (!resp.ok) {
        throw new Error(data.detail || `HTTP ${resp.status}`);
      }
      state.results[toolId] = transformFn(data);
      const dot = document.getElementById(`dot-${toolId}`);
      if (dot) dot.classList.add("has-result");
      showToast(`${TOOLS[toolId].title} complete!`);
    } catch (err) {
      state.error = err.message || "Failed to connect to FastAPI backend.";
    } finally {
      state.loading = false;
      renderOutputPane();
    }
  }

  // File Upload Handler
  async function handleFileUpload(file) {
    if (!file) return;
    const ext = file.name.split(".").pop().toLowerCase();
    if (!["pdf", "docx", "txt"].includes(ext)) {
      showToast("Unsupported file. Use .pdf, .docx, or .txt");
      return;
    }
    const formData = new FormData();
    formData.append("file", file);
    showToast(`Parsing ${file.name}...`);
    try {
      const resp = await fetch("/local/parse-file", { method: "POST", body: formData });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || "File parse failed");
      textarea.value = data.text || "";
      state.filename = data.filename || file.name;
      state.totalPages = data.total_pages || 1;
      setLoadedBadge(state.filename);
      updateInputStats();
      showToast(`Loaded ${state.filename} (${state.totalPages} page(s))`);
    } catch (err) {
      showToast(`Upload error: ${err.message}`);
    }
  }

  // Navigation Switcher
  function switchView(viewId) {
    state.activeView = viewId;
    state.error = null;
    document.querySelectorAll(".nav-item").forEach((el) => {
      el.classList.toggle("active", el.dataset.view === viewId);
    });
    const meta = TOOLS[viewId] || TOOLS.overview;
    document.getElementById("crumb-group").textContent = meta.group;
    document.getElementById("crumb-active").textContent = meta.title;
    renderOutputPane();
  }

  // Render Right Output Pane
  function renderOutputPane() {
    const view = state.activeView;
    const meta = TOOLS[view];

    if (view === "overview") {
      const cardsHtml = Object.entries(TOOLS)
        .filter(([id]) => id !== "overview")
        .map(
          ([id, t]) => `
          <button class="overview-card" data-jump="${id}">
            <div class="ov-top">
              <div class="ov-icon"><i data-lucide="${t.icon}"></i></div>
              <span class="ov-group">${escapeHtml(t.group)}</span>
            </div>
            <div class="ov-title">${escapeHtml(t.title)}</div>
            <div class="ov-desc">${escapeHtml(t.desc)}</div>
          </button>`
        )
        .join("");

      outputPane.innerHTML = `
        <div class="pane-header">
          <div class="pane-title-wrap">
            <i data-lucide="layout-grid" class="pane-icon"></i>
            <h2>AI Intelligence Studio</h2>
          </div>
          <span class="category-badge">9 Capabilities</span>
        </div>
        <div class="output-body">
          <p class="tool-desc">Select a <strong>Quick Preset</strong> or upload a document on the left, then choose any capability below to get instant results.</p>
          <div class="overview-grid">${cardsHtml}</div>
        </div>
      `;
      outputPane.querySelectorAll("[data-jump]").forEach((btn) => {
        btn.addEventListener("click", () => switchView(btn.dataset.jump));
      });
      lucide.createIcons();
      return;
    }

    let controlsHtml = "";
    if (view === "summarize") {
      controlsHtml = `
        <div class="control-group">
          <span class="control-label">Summary Length</span>
          <div class="pill-selector">
            ${["Brief", "Standard", "Detailed"]
              .map((len) => `<button class="option-pill ${state.options.summarizeLength === len ? "active" : ""}" data-sum-len="${len}">${len}</button>`)
              .join("")}
          </div>
        </div>
        <button class="primary-btn" id="run-tool-btn"><i data-lucide="sparkles"></i><span>Generate Summary</span></button>
      `;
    } else if (view === "rewrite") {
      const modes = ["Rewrite", "Paraphrase", "Formal", "Casual", "Professional", "Simplify", "Expand", "Shorten"];
      controlsHtml = `
        <div class="control-group">
          <span class="control-label">Rewrite Mode</span>
          <div class="pill-selector">
            ${modes
              .map((m) => `<button class="option-pill ${state.options.rewriteMode === m ? "active" : ""}" data-rw-mode="${m}">${m}</button>`)
              .join("")}
          </div>
        </div>
        <button class="primary-btn" id="run-tool-btn"><i data-lucide="pen-line"></i><span>Rewrite Text</span></button>
      `;
    } else if (view === "qa") {
      controlsHtml = `
        <div class="control-group">
          <span class="control-label">Ask a Question Grounded in the Document</span>
          <div class="qa-input-row">
            <input type="text" class="text-input" id="qa-input" placeholder="e.g., What is the total amount due and due date?" value="${escapeHtml(state.options.qaQuestion)}" />
            <button class="primary-btn" id="run-tool-btn"><i data-lucide="send"></i><span>Ask</span></button>
          </div>
        </div>
      `;
    } else if (view === "extract") {
      controlsHtml = `
        <button class="primary-btn" id="run-tool-btn"><i data-lucide="scan-search"></i><span>Extract Entities &amp; Structured Data</span></button>
      `;
    } else if (view === "translate") {
      const langs = ["Urdu", "Arabic", "English", "Spanish", "French", "German", "Chinese", "Hindi", "Persian", "Other"];
      const isCustom = state.options.translateLang === "Other";
      controlsHtml = `
        <div class="control-group">
          <span class="control-label">Target Language (Auto RTL for Urdu / Arabic / Persian / Hebrew)</span>
          <select class="select-input" id="tr-lang-select">
            ${langs.map((l) => `<option value="${l}" ${state.options.translateLang === l ? "selected" : ""}>${l}</option>`).join("")}
          </select>
          ${isCustom ? `<input type="text" class="text-input" id="tr-custom-input" placeholder="Enter target language..." value="${escapeHtml(state.options.translateCustom)}" />` : ""}
        </div>
        <button class="primary-btn" id="run-tool-btn"><i data-lucide="languages"></i><span>Translate Document</span></button>
      `;
    } else if (view === "classify") {
      controlsHtml = `
        <button class="primary-btn" id="run-tool-btn"><i data-lucide="tags"></i><span>Classify &amp; Auto-Tag Document</span></button>
      `;
    } else if (view === "generate") {
      const gModes = ["Meeting Notes & Action Items", "Executive Brief", "Generate FAQs", "Convert to Markdown Table"];
      controlsHtml = `
        <div class="control-group">
          <span class="control-label">Content Format</span>
          <div class="pill-selector">
            ${gModes
              .map((m) => `<button class="option-pill ${state.options.generateMode === m ? "active" : ""}" data-gen-mode="${escapeHtml(m)}">${escapeHtml(m)}</button>`)
              .join("")}
          </div>
        </div>
        <button class="primary-btn" id="run-tool-btn"><i data-lucide="zap"></i><span>Generate Content</span></button>
      `;
    } else if (view === "mask-pii") {
      controlsHtml = `
        <button class="primary-btn" id="run-tool-btn"><i data-lucide="shield-check"></i><span>Scan &amp; Mask Sensitive PII</span></button>
      `;
    } else if (view === "grammar") {
      controlsHtml = `
        <button class="primary-btn" id="run-tool-btn"><i data-lucide="spell-check"></i><span>Check Spelling &amp; Grammar</span></button>
      `;
    }

    let bodyResultHtml = "";
    if (state.loading) {
      bodyResultHtml = `
        <div class="loading-box">
          <div class="spinner"></div>
          <div><strong>Working on your document...</strong><br/><span class="tool-desc">Generating ${escapeHtml(meta.title)}</span></div>
        </div>
      `;
    } else if (state.error) {
      bodyResultHtml = `<div class="error-banner"><strong>Error:</strong> ${escapeHtml(state.error)}</div>`;
    } else if (state.results[view]) {
      bodyResultHtml = renderToolResultHtml(view, state.results[view]);
    }

    outputPane.innerHTML = `
      <div class="pane-header">
        <div class="pane-title-wrap">
          <i data-lucide="${meta.icon}" class="pane-icon"></i>
          <h2>${escapeHtml(meta.title)}</h2>
        </div>
        <span class="category-badge">${escapeHtml(meta.group)}</span>
      </div>
      <div class="output-body">
        <p class="tool-desc">${escapeHtml(meta.desc)}</p>
        ${controlsHtml}
        ${bodyResultHtml}
      </div>
    `;

    bindToolEvents(view);
    lucide.createIcons();
  }

  function renderToolResultHtml(view, res) {
    if (view === "summarize") {
      const orig = Math.max(res.original_chars || getDocText().length, 1);
      const sumLen = res.summary_chars || (res.summary || "").length;
      const pct = Math.max(0, Math.round((1 - sumLen / orig) * 100));
      return `
        <div class="metrics-grid">
          <div class="metric-card"><div class="metric-label">Length Mode</div><div class="metric-value">${escapeHtml(res.length)}</div></div>
          <div class="metric-card"><div class="metric-label">Summary Size</div><div class="metric-value">${sumLen.toLocaleString()} chars</div></div>
          <div class="metric-card"><div class="metric-label">Compression</div><div class="metric-value">${pct}% shorter</div></div>
        </div>
        <div class="result-box">${renderMarkdownHtml(res.summary)}</div>
        <div class="export-bar">
          <button class="export-btn" data-act="copy"><i data-lucide="copy"></i> Copy</button>
          <button class="export-btn" data-act="pdf"><i data-lucide="file-down"></i> Export PDF</button>
          <button class="export-btn" data-act="docx"><i data-lucide="file-text"></i> Export DOCX</button>
        </div>
      `;
    }

    if (view === "rewrite") {
      return `
        <div class="metrics-grid">
          <div class="metric-card"><div class="metric-label">Applied Mode</div><div class="metric-value">${escapeHtml(res.mode)}</div></div>
          <div class="metric-card"><div class="metric-label">Output Words</div><div class="metric-value">${(res.rewritten_text || "").trim().split(/\s+/).length.toLocaleString()}</div></div>
        </div>
        <div class="result-box">${renderMarkdownHtml(res.rewritten_text)}</div>
        <div class="export-bar">
          <button class="export-btn" data-act="copy"><i data-lucide="copy"></i> Copy</button>
          <button class="export-btn" data-act="pdf"><i data-lucide="file-down"></i> Export PDF</button>
          <button class="export-btn" data-act="docx"><i data-lucide="file-text"></i> Export DOCX</button>
        </div>
      `;
    }

    if (view === "qa") {
      const historyHtml = (res.history || [])
        .slice(1)
        .map(
          (h) => `
          <div class="result-box" style="padding:12px 14px; font-size:0.84rem;">
            <strong>Q: ${escapeHtml(h.question)}</strong>
            <div style="margin-top:6px;">${renderMarkdownHtml(h.answer)}</div>
          </div>`
        )
        .join("");

      return `
        <div class="result-box">
          <div style="font-size:0.82rem; color:var(--text-muted); margin-bottom:6px;"><strong>Question:</strong> ${escapeHtml(res.question)}</div>
          ${renderMarkdownHtml(res.answer)}
        </div>
        <div class="export-bar">
          <button class="export-btn" data-act="copy"><i data-lucide="copy"></i> Copy Answer</button>
        </div>
        ${historyHtml ? `<div class="control-label" style="margin-top:6px;">Previous Questions</div>${historyHtml}` : ""}
      `;
    }

    if (view === "extract") {
      const entities = res.entities || [];
      if (!entities.length) {
        return `<div class="result-box">No entities were found in this document.</div>`;
      }
      const cats = [...new Set(entities.map((e) => String(e.Category || "Other")))];
      const activeFilter = state.options.extractFilter;
      const filtered = activeFilter === "ALL" ? entities : entities.filter((e) => String(e.Category || "Other") === activeFilter);

      return `
        <div class="metrics-grid">
          <div class="metric-card"><div class="metric-label">Total Entities</div><div class="metric-value">${entities.length}</div></div>
          <div class="metric-card"><div class="metric-label">Categories</div><div class="metric-value">${cats.length}</div></div>
        </div>
        <div class="pill-selector">
          <button class="option-pill ${activeFilter === "ALL" ? "active" : ""}" data-ent-cat="ALL">All (${entities.length})</button>
          ${cats.map((c) => `<button class="option-pill ${activeFilter === c ? "active" : ""}" data-ent-cat="${escapeHtml(c)}">${escapeHtml(c)}</button>`).join("")}
        </div>
        <div class="result-box" style="padding:0;">
          <table style="margin:0;">
            <thead><tr><th>Category</th><th>Extracted Value</th></tr></thead>
            <tbody>
              ${filtered.map((e) => `<tr><td><strong>${escapeHtml(e.Category || "")}</strong></td><td>${escapeHtml(e["Extracted Value"] || "")}</td></tr>`).join("")}
            </tbody>
          </table>
        </div>
        <div class="export-bar">
          <button class="export-btn" data-act="copy"><i data-lucide="copy"></i> Copy List</button>
          <button class="export-btn" data-act="csv"><i data-lucide="table"></i> Export CSV</button>
        </div>
      `;
    }

    if (view === "translate") {
      const rtl = isRtlText(res.translated_text, res.target_language);
      return `
        <div class="metrics-grid">
          <div class="metric-card"><div class="metric-label">Target Language</div><div class="metric-value">${escapeHtml(res.target_language)}</div></div>
          <div class="metric-card"><div class="metric-label">Text Direction</div><div class="metric-value">${rtl ? "RTL (Right-to-Left)" : "LTR (Left-to-Right)"}</div></div>
        </div>
        <div class="result-box ${rtl ? "rtl" : ""}" dir="${rtl ? "rtl" : "ltr"}">${renderMarkdownHtml(res.translated_text)}</div>
        <div class="export-bar">
          <button class="export-btn" data-act="copy"><i data-lucide="copy"></i> Copy Translation</button>
          <button class="export-btn" data-act="pdf"><i data-lucide="file-down"></i> Export PDF</button>
          <button class="export-btn" data-act="docx"><i data-lucide="file-text"></i> Export DOCX</button>
        </div>
      `;
    }

    if (view === "classify") {
      const tags = res.tags || [];
      const topics = res.key_topics || [];
      return `
        <div class="metrics-grid">
          <div class="metric-card"><div class="metric-label">Category</div><div class="metric-value">${escapeHtml(res.category || "General")}</div></div>
          <div class="metric-card"><div class="metric-label">Document Type</div><div class="metric-value">${escapeHtml(res.document_type || "Standard")}</div></div>
          <div class="metric-card"><div class="metric-label">Confidence</div><div class="metric-value">${escapeHtml(res.confidence || "High")}</div></div>
          <div class="metric-card"><div class="metric-label">Confidentiality</div><div class="metric-value">${escapeHtml(res.confidentiality || "Internal")}</div></div>
          <div class="metric-card"><div class="metric-label">Audience</div><div class="metric-value">${escapeHtml(res.target_audience || "General")}</div></div>
          <div class="metric-card"><div class="metric-label">Tone</div><div class="metric-value">${escapeHtml(res.language_tone || "Formal")}</div></div>
        </div>
        ${tags.length ? `<div><div class="control-label" style="margin-bottom:6px;">Topic Tags</div><div class="pill-list">${tags.map((t) => `<span class="tag-pill">${escapeHtml(t)}</span>`).join("")}</div></div>` : ""}
        ${topics.length ? `<div><div class="control-label" style="margin-bottom:6px;">Key Topics</div><div class="pill-list">${topics.map((k) => `<span class="topic-pill">${escapeHtml(k)}</span>`).join("")}</div></div>` : ""}
        ${res.rationale ? `<div class="result-box"><strong>Classification Rationale:</strong><br/>${renderMarkdownHtml(res.rationale)}</div>` : ""}
        <div class="export-bar">
          <button class="export-btn" data-act="copy"><i data-lucide="copy"></i> Copy Report</button>
          <button class="export-btn" data-act="pdf"><i data-lucide="file-down"></i> Export PDF</button>
          <button class="export-btn" data-act="csv"><i data-lucide="table"></i> Export CSV</button>
        </div>
      `;
    }

    if (view === "generate") {
      const isTable = res.mode.toLowerCase().includes("table") || (res.generated_content || "").includes("|---");
      return `
        <div class="metrics-grid">
          <div class="metric-card"><div class="metric-label">Generated Format</div><div class="metric-value">${escapeHtml(res.mode)}</div></div>
        </div>
        <div class="result-box">${renderMarkdownHtml(res.generated_content)}</div>
        <div class="export-bar">
          <button class="export-btn" data-act="copy"><i data-lucide="copy"></i> Copy</button>
          <button class="export-btn" data-act="pdf"><i data-lucide="file-down"></i> Export PDF</button>
          <button class="export-btn" data-act="docx"><i data-lucide="file-text"></i> Export DOCX</button>
          ${isTable ? `<button class="export-btn" data-act="csv"><i data-lucide="table"></i> Export CSV</button>` : ""}
        </div>
      `;
    }

    if (view === "mask-pii") {
      const detected = res.detected_pii || [];
      const count = res.redaction_count ?? detected.length;
      const highlighted = renderMarkdownHtml(res.masked_text).replace(/\[REDACTED[^\]]*\]/g, (m) => `<span class="redacted-token">${escapeHtml(m)}</span>`);
      return `
        <div class="metrics-grid">
          <div class="metric-card"><div class="metric-label">Items Redacted</div><div class="metric-value">${count}</div></div>
          <div class="metric-card"><div class="metric-label">Security Status</div><div class="metric-value">${count > 0 ? "Sanitized ✓" : "Clean ✓"}</div></div>
        </div>
        ${detected.length ? `<div><div class="control-label" style="margin-bottom:6px;">Detected &amp; Redacted Entities</div><div class="pill-list">${detected.map((p) => `<span class="pii-pill">${escapeHtml(p)}</span>`).join("")}</div></div>` : ""}
        <div class="result-box">${highlighted}</div>
        <div class="export-bar">
          <button class="export-btn" data-act="copy"><i data-lucide="copy"></i> Copy Sanitized</button>
          <button class="export-btn" data-act="pdf"><i data-lucide="file-down"></i> Sanitized PDF</button>
          <button class="export-btn" data-act="docx"><i data-lucide="file-text"></i> Sanitized DOCX</button>
          <button class="export-btn" data-act="csv"><i data-lucide="table"></i> Audit Log CSV</button>
        </div>
      `;
    }

    if (view === "grammar") {
      const count = res.error_count ?? 0;
      const tab = state.options.grammarTab;
      const content = tab === "corrected"
        ? renderMarkdownHtml(res.corrected_text)
        : (res.error_report && count > 0 ? renderMarkdownHtml(res.error_report) : "No spelling or grammar issues found.");
      return `
        <div class="metrics-grid">
          <div class="metric-card"><div class="metric-label">Issues Fixed</div><div class="metric-value">${count}</div></div>
          <div class="metric-card"><div class="metric-label">Proofread Status</div><div class="metric-value">${count > 0 ? "Corrected ✓" : "Clean ✓"}</div></div>
        </div>
        <div class="tabs-row">
          <button class="tab-btn ${tab === "corrected" ? "active" : ""}" data-gram-tab="corrected">Corrected Text</button>
          <button class="tab-btn ${tab === "report" ? "active" : ""}" data-gram-tab="report">Error Report (${count})</button>
        </div>
        <div class="result-box">${content}</div>
        <div class="export-bar">
          <button class="export-btn" data-act="copy"><i data-lucide="copy"></i> Copy Corrected</button>
          <button class="export-btn" data-act="pdf"><i data-lucide="file-down"></i> Corrected PDF</button>
          <button class="export-btn" data-act="docx"><i data-lucide="file-text"></i> Corrected DOCX</button>
          ${count > 0 && res.error_report ? `<button class="export-btn" data-act="report-pdf"><i data-lucide="clipboard-list"></i> Report PDF</button>` : ""}
        </div>
      `;
    }

    return "";
  }

  function bindToolEvents(view) {
    // Option selectors
    outputPane.querySelectorAll("[data-sum-len]").forEach((b) =>
      b.addEventListener("click", () => { state.options.summarizeLength = b.dataset.sumLen; renderOutputPane(); })
    );
    outputPane.querySelectorAll("[data-rw-mode]").forEach((b) =>
      b.addEventListener("click", () => { state.options.rewriteMode = b.dataset.rwMode; renderOutputPane(); })
    );
    outputPane.querySelectorAll("[data-gen-mode]").forEach((b) =>
      b.addEventListener("click", () => { state.options.generateMode = b.dataset.genMode; renderOutputPane(); })
    );
    outputPane.querySelectorAll("[data-ent-cat]").forEach((b) =>
      b.addEventListener("click", () => { state.options.extractFilter = b.dataset.entCat; renderOutputPane(); })
    );
    outputPane.querySelectorAll("[data-gram-tab]").forEach((b) =>
      b.addEventListener("click", () => { state.options.grammarTab = b.dataset.gramTab; renderOutputPane(); })
    );

    const qaInput = document.getElementById("qa-input");
    if (qaInput) {
      qaInput.addEventListener("input", () => { state.options.qaQuestion = qaInput.value; });
      qaInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") document.getElementById("run-tool-btn")?.click();
      });
    }

    const trSelect = document.getElementById("tr-lang-select");
    if (trSelect) {
      trSelect.addEventListener("change", () => { state.options.translateLang = trSelect.value; renderOutputPane(); });
    }
    const trCustom = document.getElementById("tr-custom-input");
    if (trCustom) {
      trCustom.addEventListener("input", () => { state.options.translateCustom = trCustom.value; });
    }

    // Primary Run Button
    const runBtn = document.getElementById("run-tool-btn");
    if (runBtn) {
      runBtn.addEventListener("click", () => {
        const text = getDocText();
        if (view === "summarize") {
          runFeatureApi("summarize", "summarize", { text, length: state.options.summarizeLength }, (d) => ({ ...d, length: state.options.summarizeLength }));
        } else if (view === "rewrite") {
          runFeatureApi("rewrite", "rewrite", { text, mode: state.options.rewriteMode }, (d) => ({ ...d, mode: state.options.rewriteMode }));
        } else if (view === "qa") {
          const q = (state.options.qaQuestion || "").trim();
          if (!q) { state.error = "Please enter a question first."; renderOutputPane(); return; }
          const prevHist = state.results.qa?.history || [];
          runFeatureApi("qa", "qa", { text, question: q, total_pages: state.totalPages }, (d) => ({
            question: q,
            answer: d.answer,
            history: [{ question: q, answer: d.answer }, ...prevHist].slice(0, 10),
          }));
        } else if (view === "extract") {
          state.options.extractFilter = "ALL";
          runFeatureApi("extract", "extract", { text });
        } else if (view === "translate") {
          const lang = state.options.translateLang === "Other" ? state.options.translateCustom.trim() : state.options.translateLang;
          if (!lang) { state.error = "Please enter a target language."; renderOutputPane(); return; }
          runFeatureApi("translate", "translate", { text, target_language: lang }, (d) => ({ ...d, target_language: lang }));
        } else if (view === "classify") {
          runFeatureApi("classify", "classify", { text });
        } else if (view === "generate") {
          runFeatureApi("generate", "generate", { text, mode: state.options.generateMode }, (d) => ({ ...d, mode: state.options.generateMode }));
        } else if (view === "mask-pii") {
          runFeatureApi("mask-pii", "mask-pii", { text });
        } else if (view === "grammar") {
          runFeatureApi("grammar", "grammar", { text });
        }
      });
    }

    // Export & Copy Buttons
    const res = state.results[view];
    const base = getBaseName();
    outputPane.querySelectorAll("[data-act]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const act = btn.dataset.act;
        if (!res) return;

        if (view === "summarize") {
          if (act === "copy") copyToClipboard(res.summary);
          if (act === "pdf") exportPdf(res.summary, `${base}_summary`);
          if (act === "docx") exportDocx(res.summary, `${base}_summary`);
        } else if (view === "rewrite") {
          if (act === "copy") copyToClipboard(res.rewritten_text);
          if (act === "pdf") exportPdf(res.rewritten_text, `${base}_rewritten`);
          if (act === "docx") exportDocx(res.rewritten_text, `${base}_rewritten`);
        } else if (view === "qa") {
          if (act === "copy") copyToClipboard(res.answer);
        } else if (view === "extract") {
          const entities = res.entities || [];
          if (act === "copy") copyToClipboard(entities.map((e) => `${e.Category}: ${e["Extracted Value"]}`).join("\n"));
          if (act === "csv") downloadCsv(entities, `${base}_entities.csv`);
        } else if (view === "translate") {
          if (act === "copy") copyToClipboard(res.translated_text);
          if (act === "pdf") exportPdf(res.translated_text, `translated_${base}`, res.target_language);
          if (act === "docx") exportDocx(res.translated_text, `translated_${base}`, res.target_language);
        } else if (view === "classify") {
          const md = `# Classification Report\n- Category: ${res.category}\n- Document Type: ${res.document_type}\n- Confidence: ${res.confidence}\n- Confidentiality: ${res.confidentiality}\n- Audience: ${res.target_audience}\n- Tone: ${res.language_tone}\n- Tags: ${(res.tags || []).join(", ")}\n- Topics: ${(res.key_topics || []).join(", ")}\n\n## Rationale\n${res.rationale || ""}`;
          if (act === "copy") copyToClipboard(md);
          if (act === "pdf") exportPdf(md, `${base}_classification`);
          if (act === "csv") {
            downloadCsv([
              { Attribute: "Category", Value: res.category },
              { Attribute: "Document Type", Value: res.document_type },
              { Attribute: "Confidence", Value: res.confidence },
              { Attribute: "Confidentiality", Value: res.confidentiality },
              { Attribute: "Target Audience", Value: res.target_audience },
              { Attribute: "Language & Tone", Value: res.language_tone },
              { Attribute: "Tags", Value: (res.tags || []).join("; ") },
              { Attribute: "Key Topics", Value: (res.key_topics || []).join("; ") },
              { Attribute: "Rationale", Value: res.rationale || "" },
            ], `${base}_classification.csv`);
          }
        } else if (view === "generate") {
          if (act === "copy") copyToClipboard(res.generated_content);
          if (act === "pdf") exportPdf(res.generated_content, `${base}_generated`);
          if (act === "docx") exportDocx(res.generated_content, `${base}_generated`);
          if (act === "csv") {
            const lines = (res.generated_content || "").split("\n").map((l) => l.trim()).filter((l) => l.startsWith("|") && l.endsWith("|") && !/^\|[\s\-:|]+\|$/.test(l));
            if (lines.length > 1) {
              const headers = lines[0].slice(1, -1).split("|").map((c) => c.trim());
              const rows = lines.slice(1).map((l) => {
                const cells = l.slice(1, -1).split("|").map((c) => c.trim());
                return Object.fromEntries(headers.map((h, i) => [h, cells[i] ?? ""]));
              });
              downloadCsv(rows, `${base}_table.csv`);
            } else {
              downloadCsv([{ Content: res.generated_content }], `${base}_generated.csv`);
            }
          }
        } else if (view === "mask-pii") {
          if (act === "copy") copyToClipboard(res.masked_text);
          if (act === "pdf") exportPdf(res.masked_text, `sanitized_${base}`);
          if (act === "docx") exportDocx(res.masked_text, `sanitized_${base}`);
          if (act === "csv") {
            const det = res.detected_pii || [];
            const rows = det.length
              ? det.map((item, i) => ({ "S.No": i + 1, "Redacted Entity": item, Status: "REDACTED" }))
              : [{ "S.No": 1, "Redacted Entity": "None", Status: "Clean Document" }];
            downloadCsv(rows, `pii_audit_${base}.csv`);
          }
        } else if (view === "grammar") {
          if (act === "copy") copyToClipboard(res.corrected_text);
          if (act === "pdf") exportPdf(res.corrected_text, `${base}_corrected`);
          if (act === "docx") exportDocx(res.corrected_text, `${base}_corrected`);
          if (act === "report-pdf") exportPdf(`# Grammar & Spelling Corrections Report\n\n**Total Corrections:** ${res.error_count}\n\n---\n\n${res.error_report}`, `${base}_grammar_report`);
        }
      });
    });
  }

  // Global Event Listeners
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  document.querySelectorAll("[data-preset]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const p = PRESETS[btn.dataset.preset];
      if (!p) return;
      textarea.value = p.text;
      state.filename = p.filename;
      state.totalPages = p.pages;
      setLoadedBadge(p.filename);
      updateInputStats();
      showToast(`Loaded ${p.filename}`);
    });
  });

  document.getElementById("clear-input-btn").addEventListener("click", () => {
    textarea.value = "";
    state.filename = "pasted_document.txt";
    state.totalPages = 1;
    setLoadedBadge(null);
    updateInputStats();
  });

  document.getElementById("export-source-pdf-btn").addEventListener("click", () => {
    const txt = getDocText();
    if (!txt) { showToast("Nothing to export."); return; }
    exportPdf(txt, `${getBaseName()}_source`);
  });

  textarea.addEventListener("input", updateInputStats);

  // Dropzone
  dropzone.addEventListener("click", () => fileInput.click());
  dropzone.addEventListener("dragover", (e) => { e.preventDefault(); dropzone.classList.add("dragover"); });
  dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    if (e.dataTransfer.files.length) handleFileUpload(e.dataTransfer.files[0]);
  });
  fileInput.addEventListener("change", () => {
    if (fileInput.files.length) handleFileUpload(fileInput.files[0]);
    fileInput.value = "";
  });

  // Theme Toggle
  document.getElementById("theme-toggle").addEventListener("click", () => {
    const html = document.documentElement;
    const next = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
    html.setAttribute("data-theme", next);
    const icon = document.getElementById("theme-icon");
    icon.setAttribute("data-lucide", next === "dark" ? "sun" : "moon");
    lucide.createIcons();
  });

  // Init
  updateInputStats();
  renderOutputPane();
  lucide.createIcons();
})();
