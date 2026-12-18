# Alt-Credit Engine

[![CI](https://github.com/Sonil15/alt-credit-engine/actions/workflows/ci.yml/badge.svg?branch=finance-next-2026)](https://github.com/Sonil15/alt-credit-engine/actions/workflows/ci.yml)
![Tests](https://img.shields.io/badge/tests-135%20passing-brightgreen)
![Python](https://img.shields.io/badge/python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![Model](https://img.shields.io/badge/model-glass--box%20EBM-6f42c1)
![Languages](https://img.shields.io/badge/languages-EN%20%7C%20HI%20%7C%20BN-orange)
[![Live demo](https://img.shields.io/badge/live%20demo-Render-46E3B7?logo=render&logoColor=white)](https://alt-credit-engine-finance-next.onrender.com)
[![Business case](https://img.shields.io/badge/business%20case-%E2%82%B90%20marginal%20cost%20per%20score-0a7d5a)](docs/finance_next/BUSINESS_CASE.md)
[![Docs](https://img.shields.io/badge/docs-technical-blue)](docs/finance_next/TECHNICAL.md)

> **Finance Next Hackathon 2026** (FinTech Forge, Proton Solutions) · Financial Inclusion · AI-Powered Finance · Fraud & Risk
>
> - **Live prototype:** https://alt-credit-engine-finance-next.onrender.com (free tier; the first load after idle can take about a minute)
> - **Demo video:** _link added once the Finance Next cut is recorded_
> - **Business case:** [docs/finance_next/BUSINESS_CASE.md](docs/finance_next/BUSINESS_CASE.md) · **Technical documentation:** [docs/finance_next/TECHNICAL.md](docs/finance_next/TECHNICAL.md)
> - **Simulated in this prototype:** Aadhaar eKYC, DigiLocker, OTP, liveness, the Udyam lookup and the bureau check.
> - **Live:** the what-if coach, LLM business profiling, voice, consent gating, the AES-256-GCM vault, econometrics and glass-box EBM scoring, the integrity gates, the fairness monitor and officer sign-off.
> - **New for Finance Next: the what-if coach.** A rejected or referred borrower sees the fewest realistic changes that would move them to a better band, with the points each one is worth, in English, Hindi or Bengali. The glass-box model is purely additive, so the points are exact, and every path is re-checked against the safety gates. Details in [section 5.6 of the technical doc](docs/finance_next/TECHNICAL.md#56-what-if-coach).

Alt-Credit Engine scores borrowers in India who have little or no credit history, and keeps their data private while doing it. It takes alternative data (telecom, e-commerce, geolocation, cash flow and a psychometric survey), encrypts it at rest, and turns it into model features. The output is a credit score from 300 to 900 that the EBM explains directly, along with adverse-action reason codes, sub-scores for five facets, risk-based lending terms and fairness monitoring across the portfolio.

## Architecture

```
AA Consent Gateway → Ingest API → AES-256 Vault → Preprocessing → ml_features + feature_series
                                                                        ↓
                                                    ECM + EBM Champion & Challenger Panel (CatBoost/Logistic)
                                                                        ↓
           Convergence (PDO scorecard + facets + Native Explanations + Conformal + OOD Abstention + lending) → Audit Trail
                                                                        ↓
                                                    Bank Dashboard (portfolio, model card, fairness)
```

## Features

| Feature | What it does |
|---------|-------------|
| Generative ground truth | Each synthetic borrower has a hidden creditworthiness, and defaults are drawn from it at random. The model learns from noisy features, so it can't just recover the rules that generated the labels. |
| Real econometrics | ADF and ECM run on each borrower's monthly cash-flow and telecom payment series. |
| PDO scorecard | Log-odds are converted to points: base 600, PDO 50, range 300 to 900. |
| Model panel and conformal abstention | A glass-box EBM (Explainable Boosting Machine) makes the decision, and two challengers built differently (CatBoost and logistic regression) check it. Split conformal prediction adds a statistical coverage guarantee. When a challenger would reject what the champion approves, or the champion can't commit, the case goes to a person instead of being approved automatically. |
| Out-of-distribution gate | An additive model scores each feature separately, so someone can game it by pushing a few features to extremes. A Mahalanobis-distance gate (with shrunk covariance) flags applicants whose combination of features never occurred in training. Those profiles go to review. The gate sits outside the score and never changes the PD. |
| Model card | Holdout AUC, Gini, KS, calibration and cross-validation metrics for all three models, at `/score/model/card`. |
| Reason codes | Plain-language adverse-action reasons taken directly from the EBM's additive terms. |
| Fairness report | The disparate impact ratio across protected groups. |
| Granular consent and DPDP rights | Consent in the Account Aggregator style, with a purpose, an expiry, tracked scopes and partial revocation. A borrower can revoke specific scopes (by consent ID or user ID) or ask for full erasure under DPDP Act 2023 §6/§12. Erasure deletes raw personal data and ML features and keeps the anonymised `score_decisions` record for 5 years, as RBI audit rules require. The bureau caveat is disclosed at consent time. |
| Borrower privacy dashboard | Signed-in borrowers can open `/consent?user_id=<id>` to see whether their consent is ACTIVE or REVOKED, whether their data is PRESENT or DELETED, and which scopes are tracked, and act on any of it. |
| Borrower accounts (login required) | Every borrower page (`/apply`, `/consent`, `/assessment`, `/borrower`) needs a sign-in at `/login`. Passwords are hashed with PBKDF2 and a per-account salt, login issues a revocable bearer token, and `/score/me` identifies the caller from that token. An assessment belongs to an account and can't be opened from a shared link. |
| Role-based access control | Borrowers see only their own assessment. Bank officers with the API key see the full portfolio, all scores and the admin endpoints. Portfolio endpoints refuse unauthenticated calls. |
| Five facet sub-scores | One score per data source (telecom, spending, location, cash flow, psychometric), 0 to 100 and normalised against the population. They drive the radar chart. |
| Explanations that add up | The EBM's own additive terms are exact (`base_points + Σ feature_points == credit_score`). No after-the-fact approximation such as SHAP is involved, and the points table is the same for every borrower. |
| Risk-based lending | For each applicant: the maximum loan, a risk-priced rate, the tenure and the EMI. |
| Confidence for thin files | A data-sufficiency score based on how many facets have real data behind them. Low-confidence files go to review and are never approved automatically. |
| Audit trail | Every decision is logged to the `score_decisions` table. |
| Self-seeding startup | The demo cohort loads into the database on first boot (it's idempotent), so there's no manual seed, load or train step. SQLite mode is what we use for live demos. |
| Deployment | A Docker image on Render (free tier, SQLite, self-seeding; see `render.yaml`). The docker-compose setup with Postgres is the production path and hasn't been verified end to end. |
| Multilingual psychometrics | An agent-guided assessment in English, Hindi or Bengali, scored by a deterministic rubric. The borrower picks a language once (at login or consent) and keeps it for the whole flow; the language picker is hidden on `/assessment` so it can't change mid-session. Likert questions use tap-to-select buttons. Open-ended questions have a text box, an on-screen Hindi/Bengali keyboard (Devanagari and Bengali layouts with matras, and translated Space, Backspace and Clear keys, so the device doesn't need an Indic keyboard installed) and a mic button. Voice answers go to Sarvam STT first, then Gemini, then the browser's Web Speech API, and the transcript lands in the text box so the borrower can check and edit it before submitting. An "AI voice" toggle reads the agent's prompts aloud in real Hindi and Bengali voices (Sarvam `bulbul` TTS); most devices have no `hi-IN` or `bn-IN` system voice and would otherwise stay silent. Turning the toggle off switches back to the browser's own speech synthesis. An animated screen shows while scoring runs, and time limits apply, with partial answers handled. |
| Borrower onboarding | Before consent, the borrower picks a category (Salaried, Vendor, Farmer, Student and others), a purpose that depends on the category, and a loan amount, all in English, Hindi or Bengali. Free-text fields (the business description, an "Other" purpose) have the same on-screen Hindi/Bengali keyboard as the assessment. Category selection happens here, on its own page, and no longer on the portal page. |
| LLM business profiler | Vendors and farmers describe their business in free text, in any language, typed with the on-screen Indic keyboard or a system keyboard. A Groq LLM extracts sector, vintage, turnover, seasonality and employee count, with confidence routing. When it's unsure or offline, a deterministic multilingual fallback takes over (it reads lakh and hazaar numbers and maps keywords to sectors). The borrower confirms every field before submitting, and the raw description is encrypted into the vault. |
| Affordability gate | A lending-policy check after the decision. If the model approves but the requested amount is more than the borrower can service, the outcome becomes REVIEW with an explicit counter-offer. The model's decision, PD, score and the fairness figures don't change; only the outcome the borrower sees does. |
| Self-report honesty check | Onboarding adds two model features: `business_vintage_years` (0 for individuals) and `turnover_income_consistency`, the ratio of declared to observed monthly income, clipped to [0, 1]. Inflating turnover can only hurt the applicant, because the model rewards consistency with the bank data, whatever the size of the claim. |
| Cohort-aware imputation | A data source that is missing, or whose consent was revoked, is filled with the median of the borrower's own cohort (the typical applicant) and never with a `0.0` that would count against them. Features that don't apply to a cohort, such as business vintage for a salaried worker, stay at `0.0`. The medians are learned at training time (`models_ai/imputation.py`, `artifacts/imputation_stats.json`), and committed scores didn't change. |
| What-if coach | For a REVIEW or REJECT result, the fewest realistic changes that would move the borrower to a better band, each with its exact points, on the result page (English, Hindi, Bengali) and in the Score Explainer. It only suggests behaviour a person can change, only as far as a typical peer in their cohort already is, and re-runs every step through the full engine, gates included (`convergence/coach.py`). |
| Auto-drafted decision letter and officer sign-off | Rejections and reviews get an adverse-action notice in regulator format, drafted deterministically in English, Hindi and Bengali from the model's own reason codes. A loan officer reviews and signs it from the dashboard's review queue, which stamps the officer's identity and the time, and the borrower then reads the signed letter in the app. Approvals are issued automatically. The endpoints are under `/letters`. |

## Prerequisites

- Python 3.11+
- A Groq API key (optional; without it, survey text analysis falls back to keyword rules)

## Quick start (local laptop demo; this is how we demo)

For an offline run with no Docker and no Postgres, set `USE_SQLITE=true`. The engine uses a local SQLite file and seeds itself on first boot:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
USE_SQLITE=true uvicorn api.main:app --port 8000
```

Then open http://localhost:8000/dashboard, which is already populated.

Seeding skips a database that already has data, so restarts are safe. Training stays a separate step (`POST /score/train` or `python -m models_ai.train`) so you can run the full ECM and EBM pipeline live during a demo. `SEED_ON_STARTUP` defaults to `true`; set it to `false` to start with an empty database.

## Docker and Postgres (production configuration, not yet verified)

This setup is meant for managed Postgres hosts. It seeds itself the same way, against Postgres instead of SQLite. The hosted demo runs the same Docker image with SQLite (see `render.yaml`); the Postgres compose path hasn't been verified end to end yet.

```bash
cp .env.example .env
docker compose up --build
```

Once it's fixed, Postgres is the intended production backend. A `DATABASE_URL` you provide (on Render, for example) always takes precedence over `USE_SQLITE`.

## Demo UI

| URL | What it is |
|-----|-------------|
| http://localhost:8000/ | Welcome page: choose the bank dashboard or the borrower portal |
| http://localhost:8000/login | Borrower sign-in and account creation. Required before any borrower page; on success it returns you to the `?next=` page |
| http://localhost:8000/apply | Borrower portal (sign-in required): start a new application or see earlier results, stored in the browser for the signed-in account |
| http://localhost:8000/onboard | Borrower onboarding: category, loan purpose (depends on category) and amount. Vendors and farmers describe their business for LLM extraction and confirm the fields, then move on to consent |
| http://localhost:8000/consent | RBI AA consent gateway (sign-in required), with per-scope selection and disclosure |
| http://localhost:8000/consent?user_id=`<id>` | Borrower privacy dashboard: check consent and data status, revoke specific scopes, or request erasure |
| http://localhost:8000/assessment | Multilingual psychometric chat with an agent (sign-in required; English, Hindi, Bengali). Goes to the result page when done |
| http://localhost:8000/borrower | Borrower result page (sign-in required). Shows the signed-in account's latest score, or a specific `?session=<session_id>` right after an assessment, with score, PD, decision, the EBM's drivers and the adverse-action reason codes |
| http://localhost:8000/dashboard | Bank dashboard (API key required): portfolio model panel (EBM, CatBoost, logistic), an interactive viewer for the EBM's shape functions, the facets radar, model card, fairness and lending terms |
| http://localhost:8000/docs | FastAPI Swagger UI |
| http://localhost:8000/consent/compliance | Regulatory compliance summary |

The assessment measures five traits: conscientiousness, locus of control, financial self-efficacy, present bias and attitude to debt. The agent runs the conversation, and a fixed rubric produces the score.

## API endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/health` | - | Health check and model version |
| POST | `/auth/register` | - | Create a borrower account (`login_id` + `password`); returns a bearer token |
| POST | `/auth/login` | - | Sign in to a borrower account; returns a bearer token |
| POST | `/auth/logout` | Bearer | Revoke the caller's bearer token |
| GET | `/auth/me` | Bearer | The signed-in borrower's `user_id` and `login_id` |
| GET | `/consent/authorize?user_id=` | - | RBI AA consent authorization; the optional `user_id` links the consent artifact to the borrower for status lookups |
| POST | `/consent/token` | - | AA token exchange |
| POST | `/consent/revoke` | - | Revoke consent or scopes; accepts `consent_id`, `user_id`, or specific `scopes` |
| POST | `/consent/erasure` | - | DPDP right to erasure: deletes the user's `secure_vault`, `ml_features` and `feature_series` rows and keeps the anonymised `score_decisions` |
| GET | `/consent/status/{user_id}` | - | Consent status per scope (active, revoked or unknown), data presence and erasure state, for the borrower privacy dashboard |
| GET | `/consent/compliance` | - | Regulatory compliance summary, including borrower rights and the bureau caveat |
| POST | `/ingest/{data_type}` | - | Ingest an encrypted payload (`telecom`, `ecommerce`, `geo`, `cashflow`, `survey`) |
| POST | `/ingest/ground_truth` | API Key | Store generated labels (training only) |
| POST | `/intake/submit` | Session | Submit borrower intent and business profile; checks the purpose matches the cohort, encrypts the raw description into the vault, and saves it as the latest `ApplicationIntake` |
| POST | `/intake/business-profile` | Session | Extract structured business fields from a free-text description (LLM with fallback) |
| GET | `/intake/{user_id}` | Session | The user's latest application intake |
| GET | `/intake/purposes` | - | Allowed loan purposes and business cohorts (categories) |
| GET | `/score/me` | Bearer or Session | The signed-in borrower's own score. Uses the account's bearer token if present, otherwise the temporary `X-Session-Id` issued right after an assessment |
| GET | `/score/{user_id}` | Session or API Key | Credit score for a user; borrowers can read only their own through their session, and bank officers use the API key |
| GET | `/score/` | API Key | All user scores (bank only) |
| GET | `/score/portfolio/summary` | API Key | Portfolio and fairness metrics (bank only) |
| GET | `/score/model/card` | - | Validation metrics for the EBM champion and the challengers |
| GET | `/score/model/explanations` | - | The EBM's global shape functions (bin edges and points per bin) for the interactive curves |
| POST | `/score/train` | API Key | Train the ECM, the EBM champion and the challengers (CatBoost, logistic) and fit the conformal calibration |
| GET | `/letters/me` | Session | The signed-in borrower's decision letter in `?lang=en\|hi\|bn`; `available:false` while it waits for officer sign-off |
| GET | `/letters/pending` | API Key | Officer review queue: rejection and review letters waiting for sign-off |
| GET | `/letters/{user_id}` | API Key | Officer view of a borrower's drafted or issued letter (`?lang=`) |
| POST | `/letters/{user_id}/sign` | API Key | Officer sign-off: stamps the officer ID and time and issues the letter to the borrower |
| GET | `/assessment` | - | Multilingual psychometric UI |
| POST | `/assessment/start` | - | Start an assessment session |
| POST | `/assessment/answer` | - | Submit an answer to the current item (tracks elapsed time and enforces limits) |
| GET | `/assessment/session/{session_id}` | - | Session progress and a snapshot of the trait scores |
| GET | `/speech/config` | - | Which server-side voice features are available (`stt_available`, `tts_available`); the client falls back to the browser's Web Speech API and speech synthesis when they're false |
| POST | `/speech/transcribe` | - | Transcribe mic audio (multipart: audio file and language code); returns the text |
| POST | `/speech/synthesize` | - | Turn an agent prompt into speech (JSON: text and language); returns WAV audio in Sarvam `bulbul` Indian-language voices |
| POST | `/api/verify-live-location` | - | Compare a live GPS check-in with the e-commerce delivery PIN history |

## Authentication and access control

### Borrowers (account login, required)

Every borrower page (`/apply`, `/consent`, `/assessment`, `/borrower`) redirects to `/login?next=<page>` if the caller has no valid bearer token. `POST /auth/register` and `POST /auth/login` create or sign in to an account (`login_id` + `password`, hashed with PBKDF2 and a per-account salt) and return a bearer token. The browser stores it and sends `Authorization: Bearer <token>` on later requests.

The account's `user_id` stays the same across devices and sessions, so `GET /score/me` with the bearer token returns the same assessment wherever the borrower signs in. Right after an assessment, before the redirect, `GET /score/me` also accepts the temporary in-memory `X-Session-Id` header; the account token takes priority over it.

The browser keeps a list of previous applications in localStorage, tied to the signed-in account. If a different account signs in on the same browser, those entries are hidden.

### Bank officers (API key)

Officer access needs the `API_KEY` environment variable (set in `.env`). Send the key in the `X-API-Key` header to use:
- `GET /score/`: all borrower scores
- `GET /score/portfolio/summary`: portfolio overview, model panel agreement, fairness metrics
- `GET /score/{user_id}`: any borrower's full details, with the panel and the EBM's drivers
- `POST /score/train`: train the models
- `POST /ingest/ground_truth`: add training labels

Officers can see the whole portfolio with aggregate statistics and the EBM's global curves, each borrower's score with the panel's consensus and the conformal prediction bounds, the model card and validation metrics, and the fairness dashboard. Borrowers can't see the portfolio overview (approval rates, average scores, fairness metrics), other borrowers' names, scores or data, or the admin endpoints for training and labels.

## Environment variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `SEED_ON_STARTUP` | `true` | Seed the demo cohort into an empty database on boot |
| `USE_SQLITE` | `false` | Use local SQLite instead of Postgres |
| `DATABASE_URL` | - | Managed Postgres URL (overrides `USE_SQLITE` and `POSTGRES_*`) |
| `API_KEY` | - | Alphanumeric string of 32+ characters that protects the bank endpoints (`/score/`, `/score/portfolio/summary`, `/score/train`, `/ingest/ground_truth`). If it's empty, those endpoints are open to anyone (demo only). |
| `AES_SECRET_KEY` | dev default | 64-character hex key for the AES-256-GCM vault |
| `GROQ_API_KEY` | - | Optional LLM for the psychometric agent (falls back to rules); uses `qwen/qwen3.8-27b` by default |
| `SPEECH_STT_PROVIDER` | `none` | Server-side speech-to-text: `sarvam` (first choice, tuned for Indian languages), `gemini` (fallback), or `none` (browser Web Speech API only) |
| `SARVAM_API_KEY` | - | Sarvam AI key. Powers STT when `SPEECH_STT_PROVIDER=sarvam`, and turns on the assessment's "AI voice" (server TTS) toggle whenever it's set |
| `GEMINI_API_KEY` | - | Google Gemini API key; needed if `SPEECH_STT_PROVIDER=gemini` |

See `.env.example` for the full list.

## Fairness monitoring: the 80% rule (disparate impact)

The model never receives protected attributes such as caste or community group. They're used only after scoring, to audit fairness. Every portfolio is checked with the 80% rule (also called the disparate impact or adverse impact ratio), a standard fair-lending test:

1. Compute the approval rate for each protected group (general, OBC, SC, ST, minority).
2. Divide the lowest group's rate by the highest group's rate. The result is the disparate impact ratio.
3. If the ratio is below 0.80, the model may be disadvantaging a group, and the portfolio is flagged for manual review. Nothing changes automatically.

For example, a ratio of `0.44` means the least-approved group is approved at 44% of the rate of the most-approved group. That's below 0.80, so it gets flagged. On the synthetic demo cohort, a result like this is mostly small-sample noise: protected group is assigned independently of creditworthiness, with about 20 borrowers per group. It still shows the check detecting a disparity and surfacing it, the way it would in a real deployment. The ratio, the approval rate per group and a pass or flag verdict appear at `/score/portfolio/summary` and on the dashboard's Fairness Monitor chart.

The code is in [`convergence/fairness.py`](convergence/fairness.py), with the threshold `DISPARATE_IMPACT_THRESHOLD = 0.8`.

## Bureau routing and the safety gates

Each application goes through three stages in order. First the engine checks for a traditional bureau history. Applicants without a usable one go to the alternative scorecard, which runs a hard-policy red-flag screen and then five safety gates.

```mermaid
graph TD
    Start[Borrower Application] --> Bureau[Bureau-Aware Routing Gate]
    Bureau -->|CIBIL Score >= 750| Approve[Fast-track APPROVE]
    Bureau -->|CIBIL Score < 600| Reject[Immediate REJECT]
    Bureau -->|Thin-File / No History / 600 <= CIBIL < 750| AltCredit[Alternate Credit Scorecard]
    
    AltCredit --> RedFlag[Hard-Policy Red-Flag Screen]
    RedFlag -->|Transience + zero income, OR Salaried with 5+ missed telecom| Reject
    RedFlag -->|No red flag| Score{Alternative Score}
    Score -->|Alternative Score >= 720?| Gate1[Gate 1: Data Confidence Check]
    Score -->|Alternative Score < 720?| Review[Route to REVIEW / REJECT]
    
    Gate1 -->|Confidence >= 60%| Gate2[Gate 2: Challenger Panel Agreement]
    Gate1 -->|Confidence < 60%| Review
    
    Gate2 -->|No hard conflict| Gate3[Gate 3: Conformal Prediction Set]
    Gate2 -->|Hard conflict: APPROVE vs REJECT| Review
    
    Gate3 -->|Ambiguous Set: default, no_default| Review
    Gate3 -->|Single Set: no_default| Gate4[Gate 4: Anomaly / OOD Check]
    
    Gate4 -->|Joint profile in-distribution| Gate5[Gate 5: Affordability Gate]
    Gate4 -->|Joint profile out-of-distribution| Review
    
    Gate5 -->|Requested <= Max Serviceable| AutoApprove[Auto-Approve]
    Gate5 -->|Requested > Max Serviceable| Review
```

### Bureau routing (pre-screen)

Borrowers with a strong bureau record are fast-tracked, those with a poor one are rejected, and everyone with a thin file or no history goes to the alternative engine. The bureau score counts as available when the CIBIL score is present and not `-1`.
- `cibil_score >= 750`: approved straight away (`APPROVE`) at 11% a year over 36 months, skipping alternative scoring.
- `cibil_score < 600`: rejected straight away (`REJECT`), skipping alternative scoring.
- No CIBIL score (`-1` or null), or a borderline one (`600 <= cibil_score < 750`): the full alternative scoring pipeline runs.

`score_user` in [`convergence/score_engine.py`](convergence/score_engine.py) reads the CIBIL history from the `BorrowerAccount` record and applies this routing before any feature extraction or model run.

### Hard-policy red flags (before the model)

Two fixed policy rules can force a `REJECT` regardless of the model's score. Both sit outside the model, can be audited, and are shown to borrowers on step 4 of the Score Explainer. They're implemented in `check_red_flags` in [`convergence/score_engine.py`](convergence/score_engine.py).

- **Transience without income** fires only when `spatial_variance_score > 50` and `monthly_income_mean <= 0`. It needs both conditions on purpose: moving around a lot never gets anyone rejected on its own, so a field-sales rep, a consultant or a migrant worker who moves for work goes straight on to the model. The rule targets a borrower who moves constantly and also has no verifiable income.
- **Salaried telecom default** fires when the applicant's cohort is `Salaried` and `missed_payments_count >= 5`. A salaried borrower who has missed five or more billing cycles is rejected by policy.

When a red flag fires, the outcome is set to `REJECT` and the PD to `1.0`. The model's score is still computed and shown, so the borrower can see why the veto applied. Honest caveat: the thresholds (50, ₹0, 5 cycles) are policy rules we set by hand on synthetic data. They demonstrate the two-condition design, and in production they would be recalibrated against real reject-inference data.

### The five safety gates

#### Gate 1: data sufficiency (thin file)
The engine won't auto-approve a borrower whose alternative data is very sparse. `compute_confidence` in [`convergence/facets.py`](convergence/facets.py) counts the non-null values across the active facets (telecom, e-commerce, cash flow, psychometrics) and divides `features_with_data` by `denominator`, the number of features expected for that cohort. If the result is below 60% (`confidence_pct < 60.0`, set as `LOW_CONFIDENCE_PCT` in [`convergence/score_engine.py`](convergence/score_engine.py)), `_decision_from_score` turns an `APPROVE` into `REVIEW`.

#### Gate 2: challenger agreement
The engine won't auto-approve when challenger models from different families flatly contradict the champion. `compute_agreement` in [`convergence/panel.py`](convergence/panel.py) compares the EBM champion with the CatBoost and logistic regression challengers. A hard conflict is one model saying `APPROVE` while another says `REJECT`, and it sends the case to `REVIEW`. A challenger one band away (saying `REVIEW` when the champion says `APPROVE`) is recorded as non-unanimous but doesn't block the approval: treating that much scatter as a veto pushed nearly every approval into review.

#### Gate 3: conformal prediction set
The engine won't auto-approve when the calibrated probability of default ($PD^*$) is too uncertain to call. The condition is $1 - q \le PD^* \le q$, where $q$ is a threshold learned on a held-out calibration set at 90% confidence ($\alpha = 0.10$).

In [`models_ai/conformal.py`](models_ai/conformal.py), we compute nonconformity scores on the calibration data, $S_i = 1 - p(y_i \mid x_i)$, and take $q$ as their $(1 - \alpha)$-quantile, usually capped at $0.98$ so that noise can't block every loan. At scoring time, $PD^* \le q$ puts `no_default` in the prediction set and $PD^* \ge 1-q$ puts `default` in it. When both hold, the set contains both labels, and `apply_conformal_gate` changes a tentative `APPROVE` to `REVIEW`.

#### Gate 4: out-of-distribution profile
An additive glass-box model has one structural blind spot. Because `logit(PD) = β₀ + Σ fᵢ(xᵢ)` adds up each feature's contribution separately, a gamed profile can push one or two features to flattering extremes and land in a combination the model never saw in training. Each value looks plausible; the combination is impossible. This gate catches that.

It fires when the squared Mahalanobis distance of the feature vector from the training data exceeds a calibrated threshold. The threshold is the 99th-percentile distance, so about 1% of the training population itself would go to review.

`fit_ood` in [`models_ai/ood.py`](models_ai/ood.py) learns the training mean and a shrunk (Ledoit-Wolf) precision matrix from the same rows the champion trained on. The shrinkage keeps the covariance of about 42 partly collinear features invertible. The gate is saved as plain JSON (mean vector, precision matrix and threshold), so a risk officer can read it, and no pickled estimator runs at serve time.

`apply_ood_gate` can only move `APPROVE` to `REVIEW`. It never edits a feature, never touches the PD and never overturns a rejection. Because it's an integrity filter outside the score, the EBM stays a clean glass box and the fairness figures are still computed on the model's own decision.

Honest caveat: the training population mixes several cohorts, so a single global distance can flag a borrower who is unusual but honest. That's why the gate sends cases to a person and doesn't reject them. Separate distance models per cohort are the next step.

#### Gate 5: affordability
The engine won't auto-approve a loan bigger than the borrower can service. In `evaluate_funding_gap` in [`convergence/lending.py`](convergence/lending.py), we calculate the borrower's maximum serviceable principal from their FOIR (fixed obligation to income ratio) and assessed monthly income. If the model approves the risk profile but the requested amount is higher than that maximum, the function returns `gated: True`, and `final_outcome` changes to `REVIEW` with an explicit counter-offer.

### Model performance (from `/score/model/card`)

All three models are trained and tested on the same data splits, so their numbers can be compared.

| Metric / Model | Champion (EBM) | Challenger (CatBoost) | Challenger (Logistic Regression) |
| :--- | :--- | :--- | :--- |
| Holdout AUC (20 rows) | `0.611` | `0.417` | `0.667` |
| Gini coefficient | `0.222` | - | - |
| Kolmogorov-Smirnov (KS) | `0.389` | - | - |
| CV AUC (5-fold mean ± std) | `0.721 ± 0.199` | - | - |

Source: `models_ai/artifacts/model_card.json` (100 synthetic borrowers). With a 20-row holdout these numbers are noisy. They show the pipeline works end to end and say nothing about real-world accuracy.

- Conformal calibration targets `90%` coverage ($\alpha = 0.10$) on a held-out calibration split ($N = 20$).
- The scorecard runs from 300 to 900 (base score 600, PDO 50), with prior correction to the population default rate and temperature scaling.
- The decision cutoffs live in one place, `convergence/panel.py`: APPROVE at a score of $720$ or more (PD 1.86% or lower), REVIEW from $560$, and REJECT below $560$. The live values, with their matching default probabilities, are served at `/score/model/card`.
- On a freshly seeded demo portfolio of 100 borrowers, that gives 35% approve, 47% review and 18% reject, with a mean score of 661.

### Model features (42 inputs)

The models use 42 features drawn from five alternative-data facets, onboarding answers and transaction profiles specific to each cohort. Here they are, grouped by the consent scope that covers them:

| Consent Scope | Feature Name | Description |
| :--- | :--- | :--- |
| **Telecom** | `avg_days_late` | Average days late on bill payments, or prepaid recharge delay |
| | `missed_payments_count` | Number of missed billing cycles or inactive SIM periods (includes a SIM vintage penalty) |
| | `sms_bill_delay` | Bill payment delay parsed from SMS (average days from alert to confirmation; 0.0 if the scope is revoked) |
| **E-Commerce** | `necessity_ratio` | Share of total spend that goes on essentials |
| | `avg_merchant_rating` | Average rating of the merchants used |
| | `monthly_spend_volatility` | How much e-commerce spending varies month to month |
| | `sms_spend_total` | Total monthly spend parsed from SMS notifications (0.0 if the scope is revoked) |
| **Geolocation** | `spatial_variance_score` | Entropy of delivery-address drift, from e-commerce shipping records |
| | `anchor_count` | Number of unique delivery PIN codes |
| **Cashflow** (Econometric) | `monthly_income_mean` | Estimated mean monthly cash inflow |
| | `monthly_expense_mean` | Estimated mean monthly cash outflow |
| | `cashflow_volatility` | Volatility of monthly cash flow |
| | `cash_burn_rate` | How fast cash runs down after payday (share of debits in the first 7 days after payday) |
| | `resilience_coefficient` | Co-integration coefficient from a single-equation error correction model (ECM) |
| | `adf_statistic` | Augmented Dickey-Fuller stationarity statistic, run on the detrended net cash-flow series |
| | `adf_pvalue` | P-value of the ADF test |
| | `is_stationary` | 1.0 if `adf_pvalue` < 0.05, meaning cash flow has a stable mean |
| | `trend_slope` | Slope of the linear trend fitted to the net cash-flow series |
| | `upi_lite_txn_count` | Number of UPI Lite wallet transactions, parsed from bank statement narrations (0.0 if the scope is revoked) |
| | `upi_lite_average_ticket` | Average UPI Lite transaction size (0.0 if the scope is revoked) |
| | `dbt_income_consistency` | How regularly Direct Benefit Transfer (DBT) welfare payments arrive (0.0 if the scope is revoked) |
| **Psychometric** | `conscientiousness` | Diligence and organisation (0 to 100) |
| | `locus_of_control` | Whether the borrower attributes life events to themselves or to outside forces (0 to 100) |
| | `financial_self_efficacy` | Confidence in managing financial goals (0 to 100) |
| | `present_bias` | Preference for immediate rewards over long-term planning (0 to 100) |
| | `debt_attitude` | Comfort with debt, or aversion to it (0 to 100) |
| | `response_validity` | How trustworthy the answers look (timing patterns, consistency) |
| **Onboarding** (Borrower-declared) | `business_vintage_years` | Stated years in business for a micro-enterprise (GigWorker, Farmer, Vendor; 0.0 for others) |
| | `turnover_income_consistency` | Honesty check: declared turnover against observed bank inflow (clipped to `[0.0, 1.0]`) |
| **Campus** (Student) | `upi_spend_consistency` | How consistent the student's UPI spending is (0.0 for non-students) |
| | `small_dues_payment_promptness` | How promptly small dues and utility bills are cleared (0.0 for non-students) |
| | `e_wallet_topup_frequency` | How often the e-wallet is topped up, a sign of active payment use (0.0 for non-students) |
| **Vendor** | `daily_transaction_count` | Average daily transactions for the business (0.0 for non-vendors) |
| | `average_ticket_size` | Average transaction size (0.0 for non-vendors) |
| **Farmer** | `harvest_income_spike` | Income peaks that line up with harvest seasons (0.0 for non-farmers) |
| | `input_purchase_consistency` | How regularly seed, fertiliser and other inputs are bought (0.0 for non-farmers) |
| | `enam_receipt_volume` | Verified mandi sale volumes from the e-NAM platform (0.0 for non-farmers or if the scope is revoked) |
| **Household** (Homemaker) | `utility_payment_consistency` | How regularly electricity, gas and water bills are paid (0.0 for non-homemakers) |
| | `grocery_spend_stability` | How stable monthly grocery spending is (0.0 for non-homemakers) |

### Econometric resilience model (ECM)

The cash-flow facet uses a single-equation error correction model to measure how fast a borrower recovers financially. On the monthly net cash-flow series, the system fits:
$$\Delta y_t = \alpha + \gamma (y_{t-1} - \bar{y}) + \epsilon_t$$
The resilience coefficient is $\max(0, \min(1, -\gamma))$: how quickly the account returns to its usual level after an income shock. If the Augmented Dickey-Fuller test finds the series stationary ($\text{p-value} < 0.05$), the coefficient gets a $+0.1$ boost.

### Cohort-aware imputation

Missing features, and features masked by a revoked consent scope, are filled with the median of the borrower's own cohort (Salaried, Vendor, Farmer, GigWorker and so on). A `0.0` would penalise thin-file applicants for data they never had. Features that don't apply to a cohort, such as `business_vintage_years` for a salaried worker, stay at `0.0`.

### Explanations measured against the typical applicant

The EBM's per-feature points are measured against the typical applicant's points (the population average), not against the model's raw intercept. The EBM is trained with balanced class weights, so its intercept sits near a 50% probability of default. Measured against that, low-risk applicants look good on every feature, and the explanation becomes an all-positive list. Measured against the typical applicant, a feature adds points only when the borrower beats their peers on it and subtracts points when they fall short. All-positive explanations dropped from about 50% of applicants to about 14%, and the probability of default, score and decision didn't change.

## Deployment

The hosted demo runs on Render as a Docker web service (free tier), configured by `render.yaml`: SQLite, seeding on startup, simulated data facets turned on, and a health check at `/health`.

1. Connect this GitHub repo in Render and pick the blueprint (`render.yaml`), or create a Docker web service by hand.
2. Set the secrets in the Render dashboard, not in the file: `AES_SECRET_KEY`, `API_KEY`, and optionally `GROQ_API_KEY` and `SARVAM_API_KEY`.
3. For Postgres, add a managed instance and set `DATABASE_URL` (it takes precedence over `USE_SQLITE`).

Keep `SEED_ON_STARTUP=true` (the default) so the demo dashboard has data on first boot. The older `AUTO_SEED_ON_STARTUP` flag in `scripts/entrypoint.sh` runs a different path (generate data, load it through the API, then train) and isn't needed with the bundled model artifacts.

Other ways to run it for a pitch or in production:

| Platform | Good for | Trade-off |
|----------|----------|----------|
| Render (deployed) | A hosted demo URL | Cold starts on the free tier |
| docker-compose on a Mumbai VM | Keeping data in India | You run the ops yourself |
| ngrok | A live pitch from a laptop | The URL doesn't last |

## Trying the borrower and bank flows

Borrower flow:
1. Open http://localhost:8000/apply. You're signed out, so it sends you to `/login`.
2. Create an account (login ID and password) or sign in, and you're sent back to `/apply`.
3. Click "Start New Application" to go to `/consent`.
4. Finish the consent flow, which takes you to `/assessment`.
5. Answer the assessment questions. When you finish, you land on `/borrower?session=<sessionId>`.
6. See your score, built from the EBM's points. Only your own data is visible.
7. Click "Home" to go back to `/apply`, where the result is now listed.
8. Sign out and sign in again on another browser or device. `/borrower` still finds your latest score through your account, without needing the URL.

Bank flow:
1. Set `API_KEY=test-key-123` in `.env`.
2. Restart the server.
3. Open http://localhost:8000/dashboard.
4. Add the header `X-API-Key: test-key-123` (in browser dev tools, or use curl or Postman).
5. See the portfolio overview, all borrowers, model panel agreement and the EBM curves.
6. Search for a borrower by ID to see their full details and the panel's consensus.

Access control test:
```bash
# Register (or log in) to get a bearer token
curl -X POST -H "Content-Type: application/json" \
  -d '{"login_id":"ravi_kumar","password":"secret123"}' \
  http://localhost:8000/auth/register
# {"token": "...", "user_id": "...", "login_id": "ravi_kumar"}

# Borrower can only see their own score
curl -H "Authorization: Bearer <token>" http://localhost:8000/score/me

# Borrower cannot access another borrower's score
curl -H "X-Session-Id: <their-session-id>" http://localhost:8000/score/<other-user-id>
# Response: 403 Forbidden

# Bank officer can see all scores
curl -H "X-API-Key: test-key-123" http://localhost:8000/score/

# Without API key, portfolio endpoints are blocked
curl http://localhost:8000/score/portfolio/summary
# Response: 401 Unauthorized
```

## Testing

```bash
pytest tests/ -v
```

## License

This is a hackathon prototype. It shouldn't be used in production without regulatory approval.
