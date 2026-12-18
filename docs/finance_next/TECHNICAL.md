# Technical Documentation: Alt-Credit Engine

> DRAFT for Finance Next Hackathon 2026 (Stage 3 deliverable). Structure and facts are
> final-ish; wording will be rewritten later. **[VERIFY]** marks numbers to re-check on
> the final build. **[TODO]** marks content still to add.

## 1. Overview

- what: a credit decisioning engine for thin-file borrowers (no bureau score)
- input: borrower intent + consented alternative data + a short psychometric assessment
- output: 300–900 score, probability of default (PD), decision (APPROVE / REVIEW / REJECT), reasons, loan offer, audit record
- users: borrower (web journey in EN/HI/BN), loan officer (dashboard), auditor (Score Explainer, model card)
- status: working prototype on synthetic data; identity and bureau integrations simulated (section 11)

## 2. Architecture

[TODO: architecture diagram image]

```
Borrower UI (EN/HI/BN)                     Officer UI
  register → onboard → consent → assessment   dashboard · explainer · letters
        │                                          │
        ▼                                          ▼
              FastAPI app (api/main.py, api/routes/*)
        │            │              │              │
   auth & rate   consent gate   ingestion →     scoring engine
   limit         (scopes)       AES-256-GCM     (convergence/score_engine.py)
                                vault
                                    │
                         preprocessing/* → feature store (ml_features, feature_series)
                                    │
             econometrics (ECM, ADF) → EBM champion + CatBoost/Logistic challengers
                                    │
          gates: confidence · panel agreement · conformal · out-of-distribution · affordability
                                    │
              scorecard · facets · reason codes · lending terms · decision letter
                                    │
                        score_decisions (audit trail) · fairness monitor
```

### Code map
| Folder | Responsibility |
|---|---|
| `api/` | FastAPI app and routes: auth, consent, ingestion, intake, assessment, scoring, letters, speech, frontend pages |
| `core/` | config, database, auth, security (AES vault), rate limiting, bureau mock, business profiler (LLM + fallback), seeding |
| `preprocessing/` | cleaners per data source (telecom, e-commerce, geo, cash flow, survey) → features |
| `models_econometric/` | error-correction model (resilience coefficient), ADF stationarity |
| `models_ai/` | EBM champion, CatBoost + logistic challengers, conformal, out-of-distribution gate, imputation, temperature scaling, training |
| `convergence/` | score engine, scorecard, panel/cutoffs, facets, reason codes, lending + affordability, fairness, decision letters |
| `psychometric/` | item bank (11 items: 10 forced-choice, 1 open-ended), session flow, scoring |
| `speech/` | speech provider layer (Sarvam primary, Gemini fallback, browser fallback) |
| `frontend/` | HTML/CSS/JS pages (borrower + officer), i18n |
| `tests/` | 126 automated tests (pytest) |

## 3. Tech stack

| Layer | Choice | Why |
|---|---|---|
| API | Python 3.11, FastAPI, SQLAlchemy (async) | typed, fast, auto-generated API docs at `/docs` |
| Storage | SQLite (demo), Postgres (production path) | zero-setup demo; same models on Postgres |
| ML | interpret (EBM), CatBoost, scikit-learn | glass-box champion, structurally different challengers |
| Econometrics | statsmodels | ECM + ADF on monthly cash-flow series |
| LLM | Groq (`qwen/qwen3.8-27b`) + deterministic fallback | cheap, fast; never a single point of failure |
| Speech | Sarvam STT/TTS (`bulbul:v3`) + Gemini + browser Web Speech | real Hindi/Bengali voices; free fallback |
| Frontend | vanilla HTML/CSS/JS, Jinja2 | light pages for budget phones |
| Deploy | Docker on Render (free tier) | one blueprint (`render.yaml`) |
| CI | GitHub Actions (`.github/workflows/ci.yml`) | runs the test suite on push |

## 4. Data flow (one application)

1. **identity**: Aadhaar OTP + liveness + DigiLocker (simulated) → account; registration rate limited
2. **bureau routing** (simulated): CIBIL ≥ 750 fast-track approve; < 600 reject; thin file or 600–749 → this engine
3. **intent**: category, purpose, amount; business owners describe their business in free text → LLM extracts fields → borrower confirms each field
4. **consent**: per-source scopes (telecom, e-commerce, geo, cash flow, sub-sources); unticked scopes are revoked at grant time
5. **ingestion**: raw payloads encrypted (AES-256-GCM) into the vault
6. **assessment**: 11 questions, voice or text, EN/HI/BN; open-ended answer scored by LLM with confidence routing, deterministic fallback otherwise
7. **features**: cleaners + econometrics → 42 features (README lists all) **[VERIFY count vs model card]**
8. **scoring + gates** (section 5)
9. **output**: score, decision, reasons, offer, letter; stored in `score_decisions`

## 5. Model and decision logic

### 5.1 Champion: Explainable Boosting Machine (EBM)
- additive model: score = base + Σ feature points (reconciles exactly on screen)
- monotonic constraints on risk-direction features (e.g. missed payments can only hurt or be neutral)
- prior correction to the population default rate + temperature scaling for calibrated PDs
- explanations re-centred on the typical applicant (so reasons show real negatives, not an all-green list)

### 5.2 Scorecard and cutoffs
- 300–900 PDO scorecard, base score 600, PDO 50
- APPROVE ≥ 720, REVIEW ≥ 560, REJECT < 560 (`convergence/panel.py`) **[VERIFY: model card artifact still lists 700; retrain or align]**

### 5.3 Safety gates (any one can turn APPROVE into REVIEW)
| Gate | Trigger | Method |
|---|---|---|
| 1. data confidence | < 60% of expected facets backed by real data | cohort-aware sufficiency score |
| 2. panel agreement | a challenger would REJECT what the champion APPROVES | CatBoost + logistic challengers |
| 3. conformal abstention | champion can't commit at 90% confidence | split conformal, α = 0.10 |
| 4. out-of-distribution | joint feature profile far from training data | Mahalanobis distance, shrunk covariance, 99th-percentile threshold |
| 5. affordability | requested amount > serviceable amount | FOIR-based cap, cohort-aware cash multiplier; counter-offer shown |

Plus hard red flags before scoring (e.g. high transience AND zero income → reject).

### 5.4 Missing data
- missing or revoked source → median of the borrower's own cohort (not zero)
- structurally not-applicable features (e.g. business vintage for a salaried worker) → neutral 0

### 5.5 Metrics (synthetic data, 100 borrowers)
| Metric | EBM | CatBoost | Logistic |
|---|---|---|---|
| holdout AUC (20 rows) | 0.611 | 0.417 | 0.667 |
| 5-fold CV AUC | 0.721 ± 0.199 | | |

- source: `models_ai/artifacts/model_card.json`, live at `/score/model/card`
- read as "the pipeline works", not real-world accuracy; real accuracy needs repayment data (pilot)
- [TODO: calibration plot, approve/review/reject split at current cutoffs]

### 5.6 What-if coach (in development)
Status: being built for Finance Next; this section describes the design. **[TODO: update with measured results once it ships]**

- goal: turn generic tips into an exact path to the next band, e.g. "pay your next 3 recharges on time → +N points; keep a small buffer for 2 months → +M points; together → APPROVE"
- why it can be exact: the champion is purely additive (`interactions=0`, one term per feature), so changing one feature changes one term; the coach re-runs the real model rather than estimating
- candidate changes: actionable features only (bill timeliness, balance buffer / resilience, spending and cash-flow stability, payment promptness); never fixed traits (business vintage, cohort, protected attributes) and never psychometric answers
- step size: move a feature, in its risk-safe direction only (the same direction as its monotonic constraint), to the borrower's own cohort median; no step beyond what a typical peer already shows
- search: greedy over the candidate set for the fewest steps that reach the next band (REJECT → REVIEW, REVIEW → APPROVE at 720); small feature set, so it runs in milliseconds on CPU
- gate check: each path is re-scored through all five safety gates; if a gate (e.g. affordability) would still route to review, the coach says so instead of promising approval
- surfaces: borrower result page (EN/HI/BN, after the reasons) and the officer's Score Explainer for REVIEW cases
- planned tests: suggested steps never cross a monotonic constraint the wrong way; points per step equal the score difference on re-scoring; no suggestion touches non-actionable or psychometric features

## 6. Fraud and abuse controls

- out-of-distribution gate (gamed profiles) — demo: "Simulate gamed applicant" on the Score Explainer
- Udyam reuse check: one business registration can back only one identity (HTTP 400 on reuse)
- application throttle: 1 assessment per borrower per 30 days (HTTP 429 with re-apply date)
- registration rate limit (3 per minute per IP) + visual CAPTCHA
- liveness / face match at eKYC (simulated)
- self-reported turnover cross-checked against bank inflows, adjusted for cash-heavy cohorts

## 7. Security and privacy

- passwords: PBKDF2 with per-account salt; revocable bearer tokens
- officer endpoints: API key; borrowers can read only their own record
- raw payloads: AES-256-GCM at rest; models read derived features, not raw PII
- consent: per-scope, revocable; revoked sources masked from model input and explanations
- erasure: deletes vault, features and series; keeps anonymised decision record for audit
- protected attributes (gender, social category, geography): self-declared, optional, used only for fairness monitoring, never as model input
- secrets via environment variables (`.env.example`); [TODO: move the demo AES key out of `render.yaml` before production]

## 8. Fairness

- approval-rate parity per group, 80% rule, on gender / geography / social category
- "insufficient data" shown instead of a false pass when a group has no approvals
- `convergence/fairness.py`, dashboard Fairness Monitor

## 9. API reference

- interactive docs: `/docs` (Swagger) on any running instance
- endpoint table: README "API Endpoints"
- [TODO: 3 example requests/responses: register, submit intake, get score]

## 10. Running, testing, deploying

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
USE_SQLITE=true uvicorn api.main:app --port 8000      # self-seeds demo data
python -m pytest tests/ -q                            # 126 tests
```
- deploy: Render blueprint `render.yaml` (Docker, SQLite, self-seeding, health check `/health`)
- Postgres via `docker-compose.yml` (not yet verified end to end)

## 11. Simulated vs live

| Live | Simulated |
|---|---|
| scoring pipeline, all gates, econometrics | Aadhaar eKYC / OTP (`123456`), DigiLocker |
| LLM profiling + answer scoring (+ fallbacks) | liveness / face match |
| speech in/out | CIBIL bureau check |
| consent gating, vault, erasure | Udyam registry lookup |
| fairness monitor, letters + officer sign-off | alternative-data feeds (synthetic borrowers) |

## 12. Known limitations and next steps

- synthetic data only → shadow pilot + retrain on real repayment outcomes
- consent state held in process memory → move to the database
- one global out-of-distribution model → per-cohort models
- Postgres compose path unverified → fix + load test
- what-if coach (section 5.6): in development for Finance Next

## 13. Team

- [TODO: names, roles, contact]
