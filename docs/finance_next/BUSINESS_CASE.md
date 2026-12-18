# Business Case: Alt-Credit Engine

> DRAFT for Finance Next Hackathon 2026. Wording will be rewritten later.
> Items marked **[VERIFY]** need a checked source or a current price before submission.
> Items marked **[ASSUMPTION]** are illustrative inputs; the formulas are what matter.

## 1. The problem, from the lender's side

- thin-file applicants (no bureau score) arrive every day: vendors, farmers, gig workers, homemakers, students
- today the lender has 2 bad options:
  - reject them: lost interest income, missed priority-sector / inclusion targets
  - underwrite them by hand: a loan officer spends time on a small-ticket loan, and the cost eats the margin
- result: small loans to new-to-credit people are unprofitable to assess, so they don't get assessed
- one cited stat on credit-invisible adults in India goes here **[VERIFY: credit bureau report or World Bank Global Findex]**

## 2. What we sell

A credit **decisioning service** for thin-file applicants, delivered as:
- a scoring API (application in, score + decision + reasons + loan offer out)
- the borrower journey (consent, vernacular voice assessment) the lender can white-label
- the officer dashboard (review queue, explainer, fairness monitor, letter sign-off)

What the lender gets per application:
- a 300–900 score, probability of default, decision (approve / review / reject)
- plain-language reasons + improvement tips, in EN/HI/BN
- *(in development)* a what-if coach: the exact steps, with points, that would move a rejected or referred borrower to the next band
- a loan offer the borrower can actually afford (or a counter-offer)
- an audit record a regulator can replay step by step

## 3. Customers (who pays)

| Segment | Why they buy | Entry point |
|---|---|---|
| Public-sector and small finance banks | inclusion targets, branch staff time, audit pressure | pilot in one district, via business-correspondent kiosks |
| NBFCs and microfinance lenders | high volume of small tickets, need cheap decisions | API integration |
| Embedded lenders (marketplaces, agri platforms, gig platforms) | want to offer credit to their own users | API + white-label borrower flow |

The borrower never pays.

## 4. Pricing (proposal)

- **pay per decision**, tiered by monthly volume **[ASSUMPTION, to test with a pilot lender]**:
  - up to 10,000 decisions: ₹15 each
  - 10,000 to 1,00,000: ₹10 each
  - above 1,00,000: ₹6 each
- optional platform fee for the officer dashboard: ₹X per branch per month **[ASSUMPTION]**
- pilot: 3 months free in shadow mode (engine scores in parallel, humans still decide), so the lender can compare before paying

## 5. Our cost per decision (unit economics)

What one application uses (from the code):
- scoring (econometrics + EBM + challengers + gates): CPU only, milliseconds, ~₹0
- LLM calls: at most 2 (1 open-ended answer score, 1 business-profile read for business owners)
- text-to-speech: up to ~12 prompts (11 questions + intro) when the borrower turns on the AI voice
- speech-to-text: 1 answer when the borrower uses the mic
- every AI call has a free fallback (deterministic scorer, offline extractor, browser voice), so the floor cost is ₹0

Cost formula:
```
C = 2 × p_llm + 12 × p_tts + 1 × p_stt + p_infra
```
- p_llm, p_tts, p_stt: current per-call prices **[VERIFY: Groq and Sarvam price pages]**
- p_infra: hosting cost / decisions per month **[ASSUMPTION]**
- expectation to check: C stays well under ₹2 per decision, so gross margin stays above ~85% at the ₹10 tier **[VERIFY once prices are in]**

## 6. Value to the lender (worked example)

Per 1,000 thin-file applications **[ASSUMPTION for every input; replace with pilot data]**:

| Input | Value |
|---|---|
| applications decided automatically (approve or reject) | ~70% → 700 **[VERIFY: current approve/review/reject split at the 720 cutoff]** |
| officer time saved per auto-decided file | 45 min |
| loaded officer cost | ₹500 per hour |
| our fee | ₹10 per decision |

```
officer cost saved = 700 × 0.75 h × ₹500 = ₹2,62,500
our fee            = 1,000 × ₹10       = ₹10,000
net saving         ≈ ₹2,52,500 per 1,000 applications (~26× the fee)
```

Plus value not counted above:
- **new revenue**: thin-file borrowers who would have been rejected outright now get a fair decision
- **fewer bad auto-approvals**: 5 safety gates send doubtful cases to a human instead of lending silently
- **lower compliance cost**: reasons, fairness checks and signed notices are produced automatically
- **a pipeline of future borrowers** *(what-if coach, in development)*: a rejected applicant leaves with a concrete plan instead of a dead end, so the lender keeps them and can re-assess when the data shows the change

## 7. Why us (positioning)

| Typical alternative-data scorer | Alt-Credit Engine |
|---|---|
| black-box model + after-the-fact explanation | the model itself is readable; points add up to the score |
| English-only forms | Hindi and Bengali, with voice in and out |
| missing data treated as bad | missing data treated as typical for the borrower's group |
| always gives an answer | abstains and routes to a human when unsure |
| "rejected" is the end of the conversation | an exact path to approval, step by step *(in development)* |
| consent as one checkbox | per-source consent; revoking removes the data from the score |

## 8. Go-to-market

1. **Shadow pilot** (3 months): one lender, one district, 15–20 business-correspondent kiosks; engine scores in parallel; measure agreement with officers, review rate, completion time in Hindi/Bengali
2. **Controlled lending** (6 months): engine decides a capped share of small tickets; retrain on real repayment data; set per-group thresholds
3. **Scale**: API for NBFCs and embedded lenders; add more languages

## 9. Risks and how we handle them

| Risk | Mitigation |
|---|---|
| model trained on synthetic data | shadow pilot first; retrain on real outcomes before any live lending |
| data access depends on partners | consent-manager / Account Aggregator rails; every source is optional and missing data is handled |
| regulation (digital lending rules, data protection) | consent-first design, data erasure, audit trail, human sign-off on rejections |
| LLM / speech vendor changes | provider layer + free fallbacks already built; the fallback kept the app working through two upstream model retirements |

## 10. KPIs to report from a pilot

- % of applications decided automatically
- officer minutes per application, before vs after
- agreement rate between engine and officers
- 30/60/90-day delinquency of engine-approved loans vs the lender's baseline
- assessment completion rate by language
- fairness: approval-rate ratio across groups (80% rule)
