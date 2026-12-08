# Code Relay 5.0 (IIT Bhubaneswar) — Round 1 Pitch Deck Source
> **Upload this file as a source to NotebookLM → Generate Slide Deck.**
> **Track:** Web2 · AI for Bharat (Sub-track 03: FinTech & Financial Inclusion)
> **Tier:** Prototype (+10 Build Bonus)
> **Team:** Bubbleguppies

---

## Design & Visual Direction (Instructions for NotebookLM)

- **Aesthetic:** Minimalist, editorial, Swiss-grid clarity. Think Stripe / Linear / RBI whitepaper meets modern Bharat FinTech.
- **Color Palette:** Warm alabaster background (`#FAF9F6`), deep charcoal-ink typography (`#111827`), muted slate secondary text (`#4B5563`), single deep crimson-terracotta accent (`#9F1239`) paired with subtle emerald (`#065F46`) for safe/verified states and amber (`#B45309`) for review gates.
- **Typography & Density:** High whitespace (at least 35% open canvas per slide). Bold oversized titles, max 3–5 concise bullet points or 1 structured diagram/table per slide. **No walls of text.** Use numbers, visual flows, and crisp labels.
- **Slide Budget:** Exactly **10 slides** (matches the Code Relay 5.0 hard cap of max 10 slides).
- **Important Naming Rule:** Strictly white-label the lender as **"the bank"** or **"Data Fiduciary"** (do not name any specific bank).

---

## Slide 1 — Title & Identity
**[Layout: Minimalist Cover — Asymmetric typography, large title left, clean metadata block right]**

- **Title:** **Alt-Credit Engine**
- **Subtitle:** Privacy-First, Glass-Box Credit Inclusion & First-Time Credit Guide for Bharat
- **Track:** Web2 · AI for Bharat — Sub-track 03: FinTech & Financial Inclusion
- **Team:** Bubbleguppies · Code Relay 5.0 (IIT Bhubaneswar)
- **One-Line Hook:** *Most teams build a black box and bolt on an explanation. We built an auditable glass-box decider that speaks the borrower's language, respects revocable consent, and knows when to ask a human.*

---

## Slide 2 — The Problem & The Last User
**[Layout: Split Contrast — Left: Bold Hero Stat / Persona | Right: 3 Structural Failures]**

- **The Last User:** Thin-file, New-to-Credit Indians — street vendors, small farmers, gig workers, homemakers running home micro-businesses, and students — often using budget phones, low literacy, or regional languages (Hindi, Bengali) with zero CIBIL footprint.
- **What They Lose Today:**
  1. **Unfair Rejection:** Rigid 1:1 bank-vs-declared turnover checks penalize cash-heavy merchants (e.g., farmers/vendors operating 60–80% in cash), and naive models fill missing data with `0.0` (treating missingness as risk).
  2. **Language & Literacy Exclusion:** English-only web forms and silent OS speech synthesis lock out vernacular and low-literacy borrowers.
  3. **Opaque Black-Box Denials:** Post-hoc SHAP explanations narrate an opaque model without telling the borrower *why* they were flagged or *how* to qualify next time.

---

## Slide 3 — Product Idea & Differentiation
**[Layout: Comparison Matrix — "Legacy / Typical Hackathon ML" vs. "Alt-Credit Engine"]**

- **In One Line:** An end-to-end, consent-first alternative credit engine producing a **300–900 PDO scorecard**, five-facet profile, and localized decision notice in English, Hindi, and Bengali.
- **Why It's Different (Already Built in Round 1 Prototype):**

| Dimension | Typical Credit AI | Alt-Credit Engine (Bubbleguppies) |
|---|---|---|
| **Core Model** | Black-box tree + post-hoc SHAP | **Monotonic Glass-Box EBM** (`base + Σ points = score` exact) |
| **Missing Data** | Zero-filled (penalizes thin files) | **Cohort-aware median imputation** (missing ≠ bad) |
| **Vernacular Access** | English forms / text-only | **EN/HI/BN Voice-first** (Sarvam TTS/STT + in-page Indic keyboard) |
| **Accountability** | Silent auto-reject or opaque score | **5 Safety Gates + Officer-signed EN/HI/BN decision notice** |

---

## Slide 4 — End-to-End User Journey (With Assisted Mode)
**[Layout: Clean 6-Step Horizontal Flow Diagram with Borrower & Officer Lanes]**

1. **Identity & Pre-Screen:** Aadhaar eKYC + DigiLocker + live face-match check; CIBIL/PAN routing fast-tracks prime (`≥750`), rejects subprime (`<600`), and routes thin-files (`-1` or `600–749`) here.
2. **Intent Onboarding:** Cohort-aware purpose & amount capture (Salaried, Vendor, Farmer, Gig Worker, Student, Homemaker) + LLM/offline business profiler confirmed by the borrower.
3. **Granular AA Consent:** Sahmati-style nested scope toggles (telecom, e-commerce pin-entropy, cashflow, e-NAM/ONDC/UPI Lite) with DPDP erasure & partial revocation.
4. **Vernacular Voice Assessment:** 10-trait conversational psychometric chat read aloud via Sarvam `bulbul` AI voice, answered via mic STT or on-screen Devanagari/Bengali keyboard.
5. **Glass-Box Scoring & 5 Safety Gates:** ECM/ADF cashflow econometrics + EBM scorecard + Challenger panel + Conformal + Mahalanobis OOD + Affordability FOIR gate.
6. **Human Sign-Off & Delivery:** Borderline/Review/Reject files queue for an officer; signed tri-lingual notice returns privately to the borrower's authenticated account.

---

## Slide 5 — AI for Bharat Pillar Map (5 of 6 Pillars)
**[Layout: Clean 5-Card Grid — Each card strictly states: Pillar | Where in Journey | Why Solution Fails Without It]**

1. **Privacy & Consent *(Compulsory)***
   - *Where:* `/consent` AA gateway, AES-256-GCM vault, `/consent/revoke`, `/consent/erasure`, RBAC.
   - *Fails without it:* Violates DPDP Act §6/§12; unconsented scoring destroys borrower trust and legality.
2. **Inclusive Access**
   - *Where:* End-to-end EN/HI/BN UI, Sarvam TTS audio prompts, mic STT review box, in-page Indic matra keyboard.
   - *Fails without it:* Budget Androids lack `hi-IN`/`bn-IN` voices/keyboards; low-literacy users drop out before finishing.
3. **Interoperability**
   - *Where:* CIBIL routing, DigiLocker eKYC, Udyam MSME verification, e-NAM mandi receipts, DBT/APBS, UPI Lite & ONDC.
   - *Fails without it:* Forces informal workers to scan/upload paper proofs they do not have.
4. **Auditability & Human Oversight**
   - *Where:* Monotonic EBM curves, 5 abstention gates, `score_decisions` table, 8-stage lineage trace, officer sign-off queue.
   - *Fails without it:* Unchecked ML silently auto-lends to gamed profiles or denies borrowers without regulator-valid reasons.
5. **Low-Bandwidth & Offline *(Active Fallback + Round 2 PWA/SMS)***
   - *Where:* Lightweight HTML/JS, deterministic offline LLM fallback today; Offline BC PWA queue + SMS/IVR status in Round 2.
   - *Fails without it:* Rural Business Correspondents lose applications on 2G/patchy village networks.

---

## Slide 6 — Exception & Failure Drill (Top 3 Failure Modes)
**[Layout: 3-Row Fault-Tree Table — Trigger | Automated System Action | Human Recovery]**

1. **LLM or Speech API Outage / Low Confidence**
   - *System Action:* Automatically routes from Groq (`qwen/qwen3.8-27b`) to a **deterministic EN/HI/BN keyword+negation scorer**; Sarvam STT/TTS degrades cleanly to browser Web Speech API without blocking submission.
   - *Human Visibility:* Warning logged; assessment completes normally with zero dropped state.
2. **Consent Revoked or Sparse Thin-File Data**
   - *System Action:* Revoked scopes are strictly masked from model inputs and explanations; missing features impute to the **borrower's own cohort median** (never `0.0`). If data confidence drops `<60%`, **Gate 1** overrides `APPROVE → REVIEW`.
   - *Human Visibility:* Officer dashboard & borrower page display *"thin-file / consent-withdrawn"* review notice.
3. **Gamed Profile or Over-Leveraged Loan Ask**
   - *System Action:* **Gate 4 (Ledoit-Wolf Mahalanobis OOD)** catches individually-flattering-but-jointly-impossible feature vectors (e.g., max income + zero volatility); **Gate 5 (Affordability FOIR)** catches asks exceeding serviceable EMI. Both flip `APPROVE → REVIEW`.
   - *Human Visibility:* Officer sees exact gate trigger + anomaly distance; borrower sees counter-offer cap or personal-review assurance.

---

## Slide 7 — Current Prototype Architecture & Stack (Working Today)
**[Layout: Clean Layered Architecture Diagram + Tech Stack Summary]**

- **Frontend:** Vanilla HTML/CSS/JS + Jinja2 (`EN`/`HI`/`BN`), in-page Indic virtual keyboards, interactive EBM shape-function viewer, 8-stage **Score Explainer** audit trace.
- **Backend & Security:** Python 3.11+, FastAPI, SQLAlchemy (async), PBKDF2 salted bearer auth, API-key officer RBAC, AES-256-GCM field vault, visual CAPTCHA + IP rate limiting, Udyam velocity check.
- **Econometrics & ML:** `statsmodels` (ECM resilience + ADF stationarity), `interpret-core` (**Monotonic EBM Champion**), `catboost` & `scikit-learn` (Challenger panel, Split Conformal calibration, Ledoit-Wolf OOD gate).
- **AI & Voice (Free-Tier / Open-Source Friendly):** Groq (`qwen/qwen3.8-27b`) + deterministic multilingual fallback; Sarvam STT/TTS + Web Speech fallback.
- **Data & Storage:** 100% synthetic/anonymized cohort dataset (`SIMULATE_ALL_FACETS`), zero-config SQLite demo startup (`USE_SQLITE=true`) + Postgres/Alembic schema.

---

## Slide 8 — What We Will Build Next (Round 2 · 30-Hour Finale Plan)
**[Layout: 4-Card Build Roadmap — Explicitly distinguishing Working Round 1 Prototype vs. New Round 2 Upgrades]**

1. **Per-Cohort Anomaly & Fraud-Ring Graph Defense**
   - *Why:* Current Gate 4 uses one global Mahalanobis matrix across all cohorts, risking false flags on rare honest niches.
   - *Round 2 Build:* Train **cohort-specific precision matrices** (Salaried, Vendor, Farmer, Gig, Student, Homemaker) + cross-applicant **collusion graph** (flagging shared device/IP/delivery-PIN clusters across new Aadhaar signups).
2. **True Offline-First Assisted Mode (PWA + SMS/IVR Loop)**
   - *Why:* Rural Business Correspondents (BCs) operate on unstable 2G networks; feature-phone users lack browser status access.
   - *Round 2 Build:* **Service Worker + IndexedDB sync queue** for zero-loss offline intake + **SMS/IVR status & consent alerts**.
3. **Interactive "First-Time Credit Guide" (EBM What-If Coach)**
   - *Why:* Rejected/thin-file users need actionable coaching, not just past reason codes.
   - *Round 2 Build:* Compute exact EBM counterfactual paths (*"Clearing 2 utility bills on time adds +38 pts to cross 650"*), localized and read aloud in HI/BN.
4. **Production Consent Ledger & Cloud Deployment**
   - *Why:* Consent revocations currently live in process memory and Docker+Postgres needs hardening.
   - *Round 2 Build:* Migrate consent ledger to PostgreSQL + Alembic, repair Docker Compose pipeline, and run peak-load benchmarks.

---

## Slide 9 — Feasibility, Cost & First-District Rollout
**[Layout: 3-Column Metrics & Rollout Timeline]**

- **Unit Economics (Zero-Lock-In Stack):**
  - Core ML + Econometrics (EBM/CatBoost/ECM): **₹0 marginal inference cost** (CPU-light, sub-50ms scoring).
  - LLM + Voice: Free-tier Groq / low-cost Sarvam API with deterministic **₹0 offline fallback**.
- **Fairness & Governance Ready:**
  - Live **80% Disparate Impact Monitor** across gender, geography, and social category (post-scoring audit only; protected attributes never enter the model).
- **First-District Rollout Plan:**
  - **Phase 1 (Shadow Pilot):** 1 district via 15–20 Business Correspondent kiosks + local micro-enterprise/farmer SHGs; measure false-review rate & vernacular completion time.
  - **Phase 2 (Controlled Lending):** Calibrate red-flag & per-cohort OOD thresholds against real repayment data before scaling state-wide.

---

## Slide 10 — Team Bubbleguppies
**[Layout: Minimalist 2-Card Team Grid — Add GitHub repo & demo video links before final export]**

- **Team Name:** Bubbleguppies · **College:** IIT Kharagpur
- **Track:** Web2 · AI for Bharat (FinTech & Financial Inclusion)
- **Team Lead:** **Sonil Negi** · 4th Year, IIT Kharagpur · `sonilnegi088@gmail.com` · `9027636317`
- **Member 1:** **Gauri Rane** · 4th Year, IIT Kharagpur · `auri@kgpian.iitkgp.ac.in` · `7559283719`
- **Repo & Live Demo:** `https://github.com/Sonil15/alt-credit-engine/tree/code-relay-5` · `https://alt-credit-engine-sglg.onrender.com` · `https://drive.google.com/file/d/13j7UmZu9qh3lewn-xmEn6zHhFUUuTsxP/view?usp=sharing`
