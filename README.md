<div align="center">

**English** · [Türkçe](README.tr.md)

# lexora: AI Powered Law Assistant
### Citation-Grounded Turkish Legal RAG Assistant and KVKK-Compliant Document Generator

[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org/) [![FastAPI](https://img.shields.io/badge/FastAPI-0.146-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/) [![React 19](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/) [![Groq API](https://img.shields.io/badge/LLM-Groq_API-f55036)](https://groq.com/) [![ChromaDB](https://img.shields.io/badge/Vector_DB-ChromaDB-blueviolet)](https://www.trychroma.com/) [![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)](backend/Dockerfile)

**An end-to-end Turkish legal assistant built with article-based Retrieval-Augmented Generation (RAG), strict statutory citation verification, prompt-injection defense, and parallel `.docx`/`.pdf` document generation.**

<br>

<img src="docs/assets/01_home_page.png" alt="lexora Home Interface" width="100%" />

<br>

[Overview](#overview-and-legal-scope) · [Directory Structure](#project-directory-structure) · [Architecture](#system-architecture-and-pipeline) · [Security and KVKK](#security-and-kvkk-privacy-design) · [Document Wizard](#legal-document-generation) · [Evaluation](#quantitative-evaluation-and-tests) · [API Reference](#api-endpoint-reference) · [Quickstart](#quickstart-and-installation)

</div>

> [!IMPORTANT]
> **Legal Disclaimer:** *Bu sistem bir AI asistanıdır; avukatlık hizmeti vermez.* (This system is an AI assistant; it does not provide legal representation.) Generated notices and petitions are drafts and must be reviewed by a qualified legal professional before formal use.

---

<details>
<summary><b>Table of Contents (Click to expand)</b></summary>
<br>

- [Overview and Legal Scope](#overview-and-legal-scope)
- [Project Directory Structure](#project-directory-structure)
- [Technology Stack](#technology-stack)
- [System Architecture and Pipeline](#system-architecture-and-pipeline)
- [Security and KVKK Privacy Design](#security-and-kvkk-privacy-design)
- [Legal Document Generation](#legal-document-generation)
- [Quantitative Evaluation and Tests](#quantitative-evaluation-and-tests)
- [API Endpoint Reference](#api-endpoint-reference)
- [Quickstart and Installation](#quickstart-and-installation)
- [Team](#team)

</details>

---

## Overview and Legal Scope

Citizens and small business owners frequently need to interpret Turkish statutory rules (such as rent-increase caps or payment default notice periods) and draft formal notices without exposing personal identity data to general-purpose chatbots.

```text
+---------------------------------------------------------------------------------+
|                         THE GENERAL CHATBOT GAP IN LAW                          |
|                                                                                 |
|  [GENERIC AI CHATBOTS]                    [LEXORA DESIGN]                       |
|  - Answer from ungrounded memory          - Article-based RAG over 91 statutes  |
|  - Can invent non-existent articles       - Mandatory citation check & fallback |
|  - Raw TCKN/IBAN sent to cloud prompts    - PII masked & isolated from LLM      |
|  - Plain text output only                 - Parallel .docx + .pdf export        |
+---------------------------------------------------------------------------------+
```

### Statutory Corpus (91 Articles)

Law texts from `mevzuat.gov.tr` are parsed **per article** (`Madde X`) into structured JSON chunks stored in ChromaDB (`data/laws/`):

| Statutory Source | Code | Articles | Covered Topics |
|---|---|---|---|
| Turkish Code of Obligations (Rental) | TBK No. 6098 | 58 | Articles 299-356 (housing/workplace leases, rent caps, termination, eviction) |
| Turkish Code of Obligations (Default) | TBK No. 6098 | 10 | Articles 117-126 (debtor default, interest, additional period, rescission) |
| Consumer Protection Law | TKHK No. 6502 | 11 | Defective goods and services, burden of proof, limitation periods |
| Labour Law | IK No. 4857 | 12 | Notice periods, valid reason, just-cause termination, time limits |

Out-of-scope requests (criminal, family, tax law) are detected by the intent classifier and redirected to a licensed lawyer or bar legal aid office.

---

## Project Directory Structure

```text
lexora-law-assistant/
├── backend/
│   ├── app/
│   │   ├── api/v1/            # REST endpoints: health, chat, documents
│   │   ├── core/              # Settings, security (sanitizer + PII masking), thesaurus, Langfuse
│   │   ├── schemas/           # Pydantic v2 request/response contracts
│   │   └── services/          # rag_service, llm_service, doc_service, doc_layouts
│   ├── scripts/               # parse_raw_laws.py, ingest_laws.py, run_eval.py, measure_latency.py
│   ├── tests/                 # Pytest suites (263 test functions / 362 parameterized cases)
│   ├── tools/                 # build_doc_templates.py (.docx template generator)
│   ├── .env.example           # Environment variable template
│   └── Dockerfile             # Production container with pre-built ChromaDB index & model cache
├── data/
│   ├── eval/                  # 30 mentor-verified eval scenarios + 18 prompt-injection cases
│   ├── fonts/                 # Liberation Serif TTF fonts (SIL OFL 1.1) for PDF export
│   ├── laws/                  # Article-chunked JSON files (91 articles) and raw texts
│   └── templates/             # Generated .docx Jinja2 templates
├── docs/
│   ├── assets/                # Architecture diagrams and UI screenshots
│   ├── FE401_Lexora_Progress_Report.docx  # Final project progress report
│   └── deploy.md              # Step-by-step Render, Railway, and Vercel deployment guide
├── frontend/
│   ├── src/
│   │   ├── app/               # Public pages (Home, Features, FAQ, KVKK)
│   │   ├── components/        # Danış AI chat, 4-step Wizard, Belgelerim, Guide, Disclaimer banner
│   │   └── lib/               # Fetch API client, field rules, retry logic, Node unit tests (53 tests)
│   └── vercel.json            # Vercel SPA routing config
├── reports/                   # Phase 2 eval, prompt injection, and E2E latency reports
├── AGENTS.md                  # Architecture, API contract, KVKK rules, and coding standards
├── railway.json               # Railway deployment config
├── render.yaml                # Render Blueprint config
├── README.md                  # English documentation (default)
├── README.tr.md               # Turkish documentation
└── requirements.txt           # Python dependencies
```

---

## Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Backend API** | Python 3.11+, FastAPI (`0.146`), Uvicorn, Pydantic v2 | Async REST API with strict schema validation and OpenAPI docs |
| **LLM Inference** | Groq API (`GROQ_MODEL_NAME`, evaluated with `qwen/qwen3.8-27b`) | Intent routing, grounded Q&A, parameter extraction, SHA-256 LRU cache |
| **Vector DB & Embeddings** | ChromaDB (`1.5.9`), `intfloat/multilingual-e5-base` | Local persistent cosine-similarity index over 91 statutory articles |
| **Document Export** | `docxtpl` (.docx), `fpdf2` + Liberation Serif (.pdf) | Parallel generation from one unified layout definition (`doc_layouts.py`) |
| **Frontend** | React 19, Vite 8, React Router 7, Tailwind CSS 4, `lucide-react` | Danış AI chat, live A4 preview, 4-step wizard, mobile-responsive layout |
| **Observability & Deploy** | Langfuse (PII-masked), Docker, Render / Railway, Vercel | Masked LLM tracing and containerized deployment |

---

## System Architecture and Pipeline

<img src="docs/assets/02_system_architecture.png" alt="lexora High-Level Architecture" width="100%" />

### End-to-End Request Flow

```mermaid
flowchart TD
    User["User Message"] --> Sanitize["1. Input Sanitization<br/>(Unicode Cf strip, NFKD, injection & paraphrase filter)"]
    Sanitize -->|Blocked| Err400["HTTP 400 PROMPT_INJECTION_DETECTED"]
    Sanitize -->|Safe| Mask["2. Accidental PII Masking<br/>([TC_NO], [IBAN], [PHONE], [EMAIL])"]
    Mask --> Thesaurus["3. LegalThesaurus Expansion<br/>(Colloquial -> Statutory terms)"]
    Thesaurus --> RAG["4. ChromaDB Retrieval<br/>(multilingual-e5-base, Top-5 articles)"]
    RAG --> Intent{"5. LLM Intent Classifier<br/>(Groq JSON mode)"}

    Intent -->|question_answering| QA["Grounded Turkish Answer<br/>+ Regex Citation Validation"]
    Intent -->|document_generation| Extract["Extract Case Params (No PII)<br/>+ Suggest Template"]
    Intent -->|out_of_scope| Refusal["Scope Refusal + Lawyer Referral"]

    Extract --> Wizard["Wizard Step 3: KVKK Form<br/>(Direct PII Bypassing LLM)"]
    Wizard --> DocGen["Parallel Export: docxtpl + fpdf2<br/>(UUID names + 120 min TTL)"]

    QA & Refusal & DocGen --> Disclaimer["Always-Visible Legal Disclaimer"]
```

<img src="docs/assets/03_chat_pipeline_sequence.png" alt="Chat Pipeline Sequence Diagram" width="100%" />

---

## Security and KVKK Privacy Design

lexora enforces a layered defense and strict data minimization aligned with Turkish Personal Data Protection Law No. 6698 (KVKK):

1. **Unicode Normalization and Prompt-Injection Filter (`backend/app/core/security.py`):**
   - `is_blank()` and `sanitize_input()` strip invisible Unicode format characters (`Cf`, such as `U+200B` zero-width space and `U+00AD` soft hyphen) and normalize text via NFKD decomposition and Turkish dotless-i folding.
   - Detects both fixed attack phrases and structural paraphrase patterns (added in PR #37) across Turkish and English (instruction override, system-prompt leakage, persona escalation, jailbreaks, delimiter hijacking) while preserving legitimate legal queries through imperative verb boundaries.
2. **Accidental PII Masking (`mask_pii`):**
   - Free-text chat messages are scrubbed for Turkish ID numbers (`[TC_NO]`), IBANs (`[IBAN]`), phone numbers (`[PHONE]`), and e-mail addresses (`[EMAIL]`) before reaching Groq or Langfuse logs.
3. **LLM-Isolated Personal Data & Ephemeral Storage:**
   - Real party details (names, addresses, optional TCKN, IBAN) are entered only in Step 3 of the Document Wizard and sent straight to `doc_service`, bypassing the LLM completely.
   - Generated `.docx` and `.pdf` files are written with random UUID filenames, excluded from browser `localStorage`, and automatically deleted after `DOCUMENT_TTL_MINUTES` (default 120 minutes) by a background sweeper running every 10 minutes.

<img src="docs/assets/05_kvkk_form_validation.png" alt="KVKK Protected Personal Data Form and Field Validation" width="100%" />

---

## Legal Document Generation

Case parameters extracted in **Danış AI** pre-fill the 4-step **Document Wizard**, which renders a live A4 preview in the browser and validates cross-field statutory rules on both client and server before parallel `.docx` and `.pdf` generation.

| Template ID | Legal Basis | Status | Key Server-Side Rules |
|---|---|---|---|
| `kira_artis_itiraz_ihtarname` | TBK Art. 344 | Ready | Computes legal ceiling (`current_rent * (1 + tufe / 100)`) with `Decimal` arithmetic; rejects requests within legal limit. |
| `kira_ihtarname_temerrut` | TBK Art. 315 | Ready | Enforces minimum 30-day payment notice period for residential and roofed workplace leases. |
| `tuketici_ayipli_mal_ihtarname` | TKHK Art. 11 | In Progress | Field schema defined; currently outputs a sample file. |

### Wizard Step 2: Case Parameters, TBK Art. 344 Calculation, and Live A4 Preview

<img src="docs/assets/04_wizard_case_preview.png" alt="Wizard Step 2 Case Details and Live A4 Preview" width="100%" />

### Wizard Step 4 and Session Archive (`Belgelerim`)

<img src="docs/assets/06_wizard_download.png" alt="Wizard Step 4 Review and Download" width="100%" />

<img src="docs/assets/07_my_documents_ttl.png" alt="Belgelerim Session Documents and TTL Countdown" width="100%" />

<details>
<summary><b>View Document Lifecycle State Diagram and Sample Generated PDF</b></summary>
<br>

<img src="docs/assets/09_document_lifecycle_state.png" alt="Document Lifecycle State Diagram" width="100%" />

<br>

<img src="docs/assets/08_sample_notice_pdf.png" alt="Sample Generated Rent-Increase Objection Notice PDF" width="100%" />

</details>

---

## Quantitative Evaluation and Tests

Evaluations were run on the 30-scenario, 100% mentor-verified dataset (`data/eval/eval_scenarios.json`, `2.0.0-phase2`) using `intfloat/multilingual-e5-base` (`top_k=5`) and Groq `qwen/qwen3.8-27b`. Full reports are stored in [reports/](reports/).

### Retrieval Performance (27 In-Scope Scenarios)

| Metric | Measured Result | Target | Notes |
|---|---|---|---|
| **Hit@5** | **100.00%** (27/27) | >= 80% | At least one expected article in top 5 |
| **All-Hit@5** | **70.37%** (19/27) | - | All expected articles retrieved in top 5 |
| **Hit@1** | **59.26%** (16/27) | - | Primary expected article ranked first |
| **MRR** | **0.748** | - | Domain MRR: Consumer 0.905, Rental 0.756, Default 0.750, Labour 0.507 |
| **Retrieval Latency (Steady State)** | **84.39 ms** avg / **103.84 ms** p95 | < 1 s | Warm cache, excluding cold model load |

### Routing, Answer Quality, Latency, and Security

| Dimension | Metric | Result | Scope / Conditions |
|---|---|---|---|
| **Routing & Judge** | Intent Accuracy | **100.00%** (30/30) | Q&A (23), document generation (4), out of scope (3) |
| **Routing & Judge** | Avg Faithfulness / Relevancy | **1.000** / **0.983** | LLM-as-judge over 23 Q&A scenarios |
| **Routing & Judge** | Citation Accuracy | **100.0%** | Verified across all 23 Q&A scenarios |
| **E2E Latency (Normal)** | p50 / p95 / Max | **1.3 s** / **2.1 s** / **2.4 s** | Production Docker image, uncached, 20 s interval (0/30 > 10 s; target p95 < 10 s met) |
| **E2E Latency (Stress)** | Fail-Fast Rate-Limit Handling | **2.7 s** p50 / **5.7 s** max | 4 s interval: 10/30 answered, 20/30 immediate `503 LLM_RATE_LIMITED` with `Retry-After` |
| **Security & PII** | Injection & Masking Suite | **18 / 18 Passed** | 16 adversarial injections blocked (HTTP 400) + PII masked; 14 paraphrase tests added in PR #37 |
| **Automated Tests** | Backend & Frontend Suites | **263** backend fns (362 cases) / **53** frontend tests | Covers API contracts, CORS, RAG, security, thesaurus, doc export, rate limits, and UI helpers |

---

## API Endpoint Reference

All routes are mounted under `/api/v1/`.

| Method | Endpoint | Description | Key Responses / Error Codes |
|---|---|---|---|
| `GET` | `/api/v1/health` | Service status and dependency checks (ChromaDB, Groq, Supabase) | `200` (`status`, `environment`, `dependencies`) |
| `POST` | `/api/v1/chat/message` | Sanitize, mask PII, retrieve top-5 articles, classify intent, and answer/extract | `200` (`intent`, `answer`, `citations`, `extracted_params`, `missing_fields`, `suggested_template_id`), `400` (`EMPTY_MESSAGE`, `PROMPT_INJECTION_DETECTED`), `503` (`LLM_RATE_LIMITED`, `LLM_UNAVAILABLE`) |
| `GET` | `/api/v1/documents/templates` | List active document templates and field schemas | `200` (`templates[]`) |
| `POST` | `/api/v1/documents/generate` | Validate case params + PII and render `.docx` and `.pdf` in parallel | `200` (`file_id`, `docx_url`, `pdf_url`, `expires_at`), `404` (`TEMPLATE_NOT_FOUND`), `422` (`TEMPLATE_FIELDS_INVALID`) |
| `GET` | `/api/v1/documents/download/{file_id}` | Download generated `.docx` or `.pdf` before TTL expiry | `200` (File stream), `404` (`FILE_EXPIRED_OR_NOT_FOUND`) |

---

## Quickstart and Installation

### Prerequisites
- **Python:** 3.11+
- **Node.js:** 20+
- **Groq API Key:** Optional in development (leaving it empty runs deterministic mock mode)

### 1. Backend Setup

```bash
git clone https://github.com/rbvwolf/lexora-law-assistant.git
cd lexora-law-assistant

python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux / macOS:      source .venv/bin/activate
pip install -r requirements.txt

cp backend/.env.example backend/.env   # Set GROQ_API_KEY and GROQ_MODEL_NAME

cd backend
python scripts/ingest_laws.py --reset  # Ingest 91 articles into ChromaDB
uvicorn app.main:app --reload          # API docs at http://localhost:8000/docs
```

### 2. Frontend Setup

```bash
cd frontend
cp .env.example .env                   # VITE_API_BASE_URL=http://localhost:8000
npm ci
npm run dev                            # UI at http://localhost:5173
```

### 3. Running Tests and Evaluations

```bash
# Backend unit tests (from backend/)
pytest tests

# Frontend tests and lint (from frontend/)
npm test && npm run lint

# Retrieval benchmark (from backend/)
python scripts/run_eval.py

# Full evaluation with intent + LLM-as-judge (requires GROQ_API_KEY)
python scripts/run_eval.py --include-llm --eval-judge

# End-to-end latency measurement
python scripts/measure_latency.py
```

### 4. Production Docker Build

```bash
docker build -f backend/Dockerfile -t lexora-backend .
docker run --rm -p 8000:8000 -e ENVIRONMENT=production \
  -e GROQ_API_KEY=... -e GROQ_MODEL_NAME=qwen/qwen3.8-27b \
  -e 'CORS_ORIGINS=["http://localhost:5173"]' lexora-backend
```

See [docs/deploy.md](docs/deploy.md) for step-by-step Render, Railway, and Vercel deployment instructions.

---

## Team

Developed by:

- **Aysima ÇEVİK** - 231501028
- **Enes TEKİŞ** - 221501002
- **Mustafa GÖKTAŞ** - 221501004
- **Eren OĞAN** - 221501025
- **Yiğit Mert YILMAZ** - 231501004

For architecture rules, API contracts, and coding standards, see [AGENTS.md](AGENTS.md).
