# Technical documentation: Alt-Credit Engine

> Draft for Finance Next Hackathon 2026 (the Stage 3 deliverable). [VERIFY] marks numbers
> to re-check on the final build, and [TODO] marks content still to add.

## 1. Overview

Alt-Credit Engine makes credit decisions for borrowers who have no bureau score. It takes
the borrower's intent (what they need and why), the alternative data they consent to
share, and a short psychometric assessment. It returns a score from 300 to 900, a
probability of default (PD), a decision (APPROVE, REVIEW or REJECT), reasons, a loan offer
and an audit record.

There are three kinds of user. Borrowers go through a web journey in English, Hindi or
Bengali. Loan officers work from a dashboard. Auditors use the Score Explainer and the
model card.

This is a working prototype on synthetic data. The identity and bureau integrations are
simulated (section 11).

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
| Folder | What it holds |
|---|---|
| `api/` | the FastAPI app and its routes: auth, consent, ingestion, intake, assessment, scoring, letters, speech, frontend pages |
| `core/` | config, database, auth, security (the AES vault), rate limiting, the bureau mock, the business profiler (LLM plus fallback), seeding |
| `preprocessing/` | one cleaner per data source (telecom, e-commerce, geo, cash flow, survey), each producing features |
| `models_econometric/` | the error-correction model (resilience coefficient) and the ADF stationarity test |
| `models_ai/` | the EBM champion, CatBoost and logistic challengers, conformal prediction, the out-of-distribution gate, imputation, temperature scaling, training |
| `convergence/` | score engine, scorecard, panel and cutoffs, facets, reason codes, lending and affordability, fairness, decision letters, what-if coach |
| `psychometric/` | the item bank (11 items: 10 forced-choice, 1 open-ended), session flow and scoring |
| `speech/` | the speech provider layer (Sarvam first, then Gemini, then the browser) |
| `frontend/` | HTML, CSS and JS pages for borrowers and officers, plus translations |
| `tests/` | 139 automated tests (pytest) |

## 3. Tech stack

| Layer | Choice | Why |
|---|---|---|
| API | Python 3.11, FastAPI, SQLAlchemy (async) | typed and fast, with API docs generated at `/docs` |
| Storage | SQLite (demo), Postgres (production path) | the demo needs no setup, and the same models run on Postgres |
| ML | interpret (EBM), CatBoost, scikit-learn | a glass-box champion and challengers built differently from it |
| Econometrics | statsmodels | ECM and ADF on monthly cash-flow series |
| LLM | Groq (`qwen/qwen3.8-27b`) plus a deterministic fallback | cheap and fast, and the app keeps working if it's down |
| Speech | Sarvam STT/TTS (`bulbul:v3`), Gemini, browser Web Speech | real Hindi and Bengali voices, with a free fallback |
| Frontend | vanilla HTML/CSS/JS, Jinja2 | light pages for budget phones |
| Deploy | Docker on Render (free tier) | one blueprint (`render.yaml`) |
| CI | GitHub Actions (`.github/workflows/ci.yml`) | runs the test suite on every push |

## 4. Data flow for one application

1. Identity: Aadhaar OTP, liveness and DigiLocker (all simulated) create the account. Registration is rate limited.
2. Bureau routing (simulated): a CIBIL score of 750 or more is fast-tracked to approval and one below 600 is rejected. Thin files and scores from 600 to 749 come to this engine.
3. Intent: the borrower picks a category, purpose and amount. Business owners describe their business in free text, an LLM extracts the fields, and the borrower confirms each one.
4. Consent: the borrower chooses scopes per source (telecom, e-commerce, geo, cash flow and their sub-sources). Any scope left unticked is revoked when consent is granted.
5. Ingestion: raw payloads are encrypted with AES-256-GCM and stored in the vault.
6. Assessment: 11 questions, answered by voice or text, in English, Hindi or Bengali. An LLM scores the open-ended answer when it's confident; otherwise a deterministic scorer does.
7. Features: the cleaners and econometric models produce 42 features (the README lists them all). [VERIFY the count against the model card]
8. Scoring and safety gates (section 5).
9. Output: score, decision, reasons, offer and letter, stored in `score_decisions`.

## 5. Model and decision logic

### 5.1 Champion: Explainable Boosting Machine (EBM)
The EBM is additive: the score is a base value plus one set of points per feature, and
the on-screen breakdown adds up to the score exactly. Features with a known risk direction
carry monotonic constraints, so missed payments, for example, can only lower the score or
leave it unchanged. We correct the model's prior to the population default rate and apply
temperature scaling so the PDs are calibrated. Explanations are measured against the
typical applicant, so the reasons show a borrower's real weak points along with the
strong ones.

### 5.2 Scorecard and cutoffs
The scorecard runs from 300 to 900, with a base score of 600 and 50 points to double the
odds (PDO). A score of 720 or more is APPROVE, 560 to 719 is REVIEW, and below 560 is
REJECT (`convergence/panel.py`). An approval needs a PD of 1.86% or lower. The `/score/model/card`
endpoint reports these cutoffs straight from the code, so the card can't drift from the engine.

### 5.3 Safety gates (any one can turn APPROVE into REVIEW)
| Gate | Trigger | Method |
|---|---|---|
| 1. data confidence | under 60% of expected facets backed by real data | cohort-aware sufficiency score |
| 2. panel agreement | a challenger would REJECT what the champion APPROVES | CatBoost and logistic challengers |
| 3. conformal abstention | the champion can't commit at 90% confidence | split conformal, α = 0.10 |
| 4. out-of-distribution | the joint feature profile is far from anything in training | Mahalanobis distance, shrunk covariance, 99th-percentile threshold |
| 5. affordability | requested amount is more than the borrower can service | FOIR-based cap with a cohort-aware cash multiplier; a counter-offer is shown |

Before scoring, a few hard red flags reject outright. One example: high transience
combined with zero income.

### 5.4 Missing data
When a source is missing or the borrower has revoked it, the engine fills its features
with the median of the borrower's own cohort, never with zero. Features that don't apply
to a borrower, such as business vintage for a salaried worker, are set to a neutral 0.

### 5.5 Metrics (synthetic data, 100 borrowers)
| Metric | EBM | CatBoost | Logistic |
|---|---|---|---|
| holdout AUC (20 rows) | 0.611 | 0.417 | 0.667 |
| 5-fold CV AUC | 0.721 ± 0.199 | | |

The figures come from `models_ai/artifacts/model_card.json` and are served live at
`/score/model/card`. They show the pipeline works end to end. Real-world accuracy can only
be measured on repayment data from a pilot.

On a freshly seeded portfolio (the same 100 borrowers the live demo shows), the split at
these cutoffs is 35% approve, 47% review and 18% reject. Scores run from 300 to 850 with a
mean of 661 (standard deviation 132), and none sit at 900.

[TODO: calibration plot]

### 5.6 What-if coach
A borrower who gets REVIEW or REJECT sees the fewest realistic changes that would move
them to a better band, each with the points it's worth. For example, one demo gig worker
at 651 (REVIEW) is told to keep the money going in and out of their account steadier
(+43 points, to 694) and to keep online spending steadier (+39, to 733), which together
reach APPROVE. Code: `convergence/coach.py`, called from `score_user(include_coach=True)`.

The numbers are exact because the champion is purely additive (`interactions=0`, one
term per feature). The coach never estimates: it re-runs the real pipeline (champion,
challengers, conformal, out-of-distribution and affordability gates, red-flag rules) on
the adjusted feature vector and reports what the engine returns.

How it picks suggestions:
- It only considers behaviour a person can change: bill and recharge timeliness, missed payments, a balance buffer, saving over time, spending and cash-flow stability, spreading spending across the month, paying small dues and utilities regularly, and putting real business activity on record (UPI QR sales, recorded input purchases, e-NAM mandi sales). It never suggests changing income, fixed traits (business vintage, cohort, protected attributes) or psychometric answers.
- It skips any feature the borrower didn't share (missing or revoked) and any feature their result page doesn't show for their cohort, using the same rule as the explanation.
- Each step moves one feature in its risk-safe direction (the direction of its monotonic constraint) to the median of the borrower's own cohort. If that can't improve the outcome, it retries at the "strong peer" level (the better 25% boundary) and tells the borrower so.
- A greedy search picks, at each step, the change that most improves the outcome and then the score, for at most 4 steps, and stops once APPROVE is reached. It takes 0.1 to 0.3 seconds per borrower on CPU.
- Every step is re-scored through all the gates. If a gate such as affordability would still send the case to review, the coach names the gate and doesn't promise approval. A step that clears a hard policy rule (for example the salaried missed-payments veto) is labelled as lifting the rule, not as ordinary points.

Borrowers see the coach on their result page in English, Hindi or Bengali. Officers see
the same steps, with the raw feature values, as step 9 of the Score Explainer.

Results on the 100-borrower demo portfolio (65 not approved): 4 get a path to APPROVE,
5 more move from REJECT to REVIEW, 41 gain points but stay in their band, and 15 get no
suggestion because they're already at their peers' level on everything they can change,
or shared no data they could change. The coach is meant to be honest about this: moving
a few behaviours to peer level rarely turns a weak file into an approval.

Tests (`tests/test_coach.py`): suggestions only use actionable features, always move in
the risk-safe direction and stay within the peer level; points add up to the final score;
missing and hidden features are never suggested; approved borrowers get no coach; and on
the real engine, applying the suggested changes through the public scoring path gives
exactly the score and outcome the coach promised.

## 6. Fraud and abuse controls

- The out-of-distribution gate catches gamed profiles. To see it, use "Simulate gamed applicant" on the Score Explainer.
- One Udyam business registration can back only one identity; reuse returns HTTP 400.
- A borrower can take one assessment every 30 days; a second attempt returns HTTP 429 with the date they can re-apply.
- Registration is limited to 3 per minute per IP and has a visual CAPTCHA.
- eKYC includes liveness and face match (simulated).
- Self-reported turnover is cross-checked against bank inflows, with an allowance for cohorts that deal mostly in cash.

## 7. Security and privacy

- Passwords are hashed with PBKDF2 and a per-account salt. Login issues revocable bearer tokens.
- Officer endpoints need an API key. Borrowers can read only their own record.
- Raw payloads are encrypted at rest with AES-256-GCM. The models read derived features and never see raw personal data.
- Consent is per scope and revocable. Revoked sources are masked from both the model's input and the explanations.
- Erasure deletes the vault entries, features and series, and keeps an anonymised decision record for audit.
- Protected attributes (gender, social category, geography) are self-declared and optional. They're used only for fairness monitoring and never as model input.
- Secrets come from environment variables (`.env.example`). On Render, the vault key is entered when the service is created (`sync: false` in `render.yaml`) and is never stored in the repo.

## 8. Fairness

The fairness monitor compares approval rates across gender, geography and social
category groups against the 80% rule. When a group has no approvals, it shows
"insufficient data" so the check can't pass by default. The code is in
`convergence/fairness.py`, and the results appear in the dashboard's Fairness Monitor.

## 9. API reference

Any running instance serves interactive Swagger docs at `/docs`. The README's "API
Endpoints" section has the full endpoint table.

[TODO: 3 example requests and responses: register, submit intake, get score]

## 10. Running, testing, deploying

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
USE_SQLITE=true uvicorn api.main:app --port 8000      # self-seeds demo data
python -m pytest tests/ -q                            # 139 tests
```

Deployment uses the Render blueprint in `render.yaml` (Docker, SQLite, self-seeding, with
a health check at `/health`). A Postgres setup exists in `docker-compose.yml` but hasn't
been verified end to end.

## 11. Simulated vs live

| Live | Simulated |
|---|---|
| scoring pipeline, all gates, econometrics | Aadhaar eKYC / OTP (`123456`), DigiLocker |
| LLM profiling and answer scoring, with fallbacks | liveness / face match |
| speech in and out | CIBIL bureau check |
| consent gating, vault, erasure | Udyam registry lookup |
| fairness monitor, letters and officer sign-off | alternative-data feeds (synthetic borrowers) |

## 12. Known limitations and next steps

| Limitation | Next step |
|---|---|
| synthetic data only | shadow pilot, then retrain on real repayment outcomes |
| consent state held in process memory | move it to the database |
| one global out-of-distribution model | one model per cohort |
| Postgres compose path unverified | fix it and load test |
| the coach's steps are set at peer level from synthetic data | re-derive peer levels and step sizes from pilot data |

## 13. Team

[TODO: names, roles, contact]
