# Business case: Alt-Credit Engine

> Draft for Finance Next Hackathon 2026. Items marked [VERIFY] need a checked source or a
> current price before submission. Items marked [ASSUMPTION] are example inputs: the
> formulas are the claim, and the values will change once a pilot lender gives us real ones.

## 1. The problem, from the lender's side

Applicants with no bureau score apply every day: street vendors, farmers,
gig workers, homemakers, students. The lender can reject them and give up the interest
income along with progress on its priority-sector and inclusion targets. Or it can have
a loan officer assess them by hand, which costs more than a small-ticket loan earns. So
small loans to people new to credit go unassessed, because assessing them loses money.

The gap is large. At the end of 2021, 408 million Indians, half of the credit-eligible
adult population (ages 20 to 65), had never held a traditional credit product such as a
loan or a credit card ([TransUnion CIBIL, April 2022](https://newsroom.transunioncibil.com/more-than-160-million-indians-are-credit-underserved/)).
Another 164 million had only a thin credit history.

## 2. What we sell

We sell a credit decisioning service for applicants with thin or no credit files. It
comes in three parts:
- a scoring API: an application goes in, and a score, decision, reasons and loan offer come out
- the borrower journey (consent and a voice assessment in the borrower's language), which the lender can put its own brand on
- the officer dashboard: review queue, Score Explainer, fairness monitor and letter sign-off

For each application, the lender gets:
- a score from 300 to 900, a probability of default and a decision (approve, review or reject)
- plain-language reasons and improvement tips in English, Hindi and Bengali
- a loan offer the borrower can actually afford, or a counter-offer
- an audit record a regulator can replay step by step
- in development: a what-if coach showing a rejected or referred borrower the exact steps, with points, that would move them to the next band

## 3. Customers

| Segment | Why they buy | Entry point |
|---|---|---|
| Public-sector and small finance banks | inclusion targets, branch staff time, audit pressure | a pilot in one district, through business-correspondent kiosks |
| NBFCs and microfinance lenders | many small loans, each needing a cheap decision | API integration |
| Embedded lenders (marketplaces, agri platforms, gig platforms) | want to offer credit to their own users | API plus the white-label borrower flow |

The lender pays. The borrower never does.

## 4. Pricing (proposal)

We charge per decision, with the rate falling as monthly volume grows. [ASSUMPTION, to
test with a pilot lender]
- up to 10,000 decisions: ₹15 each
- 10,000 to 1,00,000: ₹10 each
- above 1,00,000: ₹6 each

The officer dashboard can carry an optional platform fee of ₹X per branch per month.
[ASSUMPTION]

The pilot is free for 3 months in shadow mode. The engine scores every application in
parallel while officers still make the decisions, so the lender can compare the two
before paying anything.

## 5. Our cost per decision

Counting from the code, one application uses:
- scoring (econometrics, the EBM, the challenger models and the safety gates): milliseconds of CPU, about ₹0
- at most 2 LLM calls: one to score the open-ended answer, and one to read the business description for business owners
- up to about 12 text-to-speech prompts (11 questions plus the intro), if the borrower turns on the AI voice
- 1 speech-to-text call, if the borrower answers by mic

Every AI call has a free fallback (a deterministic scorer, an offline extractor, the
browser's own voice), so the minimum cost per decision is ₹0.

Cost formula:
```
C = 2 × p_llm + 12 × p_tts + 1 × p_stt + p_infra
```
Here p_llm, p_tts and p_stt are the current per-call prices [VERIFY: Groq and Sarvam
price pages], and p_infra is the monthly hosting cost divided by decisions per month
[ASSUMPTION]. We expect C to stay well under ₹2 per decision, which would keep gross
margin above about 85% at the ₹10 tier. [VERIFY once prices are in]

## 6. Value to the lender: a worked example

Per 1,000 thin-file applications. [ASSUMPTION for every input except the automatic-decision share, which comes from the demo portfolio; replace all of them with pilot data]

| Input | Value |
|---|---|
| applications decided automatically (approve or reject) | 53%, so 530 (the demo portfolio's 35% approve + 18% reject at the 720 cutoff) |
| officer time saved per automatically decided file | 45 min |
| officer cost including overheads | ₹500 per hour |
| our fee | ₹10 per decision |

```
officer cost saved = 530 × 0.75 h × ₹500 = ₹1,98,750
our fee            = 1,000 × ₹10       = ₹10,000
net saving         ≈ ₹1,88,750 per 1,000 applications (~19× the fee)
```

The example leaves out other gains:
- New revenue: thin-file borrowers who would have been turned away outright now get a fair decision.
- Fewer bad automatic approvals: five safety gates send doubtful cases to a person before any money goes out.
- Lower compliance cost: the engine produces the reasons, fairness checks and signed notices.
- Future borrowers (once the what-if coach ships): a rejected applicant leaves with a concrete plan, so the lender keeps them and can re-assess when their data shows the change.

## 7. How we differ from a typical alternative-data scorer

| Typical alternative-data scorer | Alt-Credit Engine |
|---|---|
| black-box model with an explanation added afterwards | the model itself is readable, and its points add up to the score |
| English-only forms | Hindi and Bengali, with voice in and out |
| missing data treated as bad | missing data treated as typical for the borrower's group |
| always gives an answer | routes the case to a person when unsure |
| a rejection ends the conversation | an exact, step-by-step path to approval (in development) |
| consent as one checkbox | consent per data source; revoking a source removes it from the score |

## 8. Go-to-market

1. Shadow pilot, 3 months: one lender, one district, 15 to 20 business-correspondent kiosks. The engine scores in parallel, and we measure how often it agrees with officers, the review rate, and how long the assessment takes in Hindi and Bengali.
2. Controlled lending, 6 months: the engine decides a capped share of small loans. We retrain on real repayment data and set thresholds per group.
3. Scale: offer the API to NBFCs and embedded lenders, and add more languages.

## 9. Risks and how we handle them

| Risk | How we handle it |
|---|---|
| the model is trained on synthetic data | shadow pilot first, then retrain on real outcomes before any live lending |
| data access depends on partners | consent-manager and Account Aggregator rails; every source is optional, and the engine handles missing data |
| regulation (digital lending rules, data protection) | consent first, data erasure, an audit trail, and human sign-off on rejections |
| LLM or speech vendors change their models | a provider layer with free fallbacks, which kept the app working through two upstream model retirements |

## 10. What we would report from a pilot

- share of applications decided automatically
- officer minutes per application, before and after
- how often the engine and officers agree
- 30, 60 and 90-day delinquency of engine-approved loans against the lender's baseline
- assessment completion rate by language
- fairness: the ratio of approval rates across groups, checked against the 80% rule
