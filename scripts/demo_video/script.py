"""Single source of truth for the demo video: narration lines, captions, chips.

Each line: id -> (narration text spoken, short on-screen caption).
Scenes reference lines in order. Chips name the problem-statement item shown.
"""

LINES = {
    # S1 title card
    "L01": ("Four hundred million Indians have no credit history. Not because they are risky, but because nobody has measured them.",
            "400M+ Indians have no credit history: unmeasured, not risky."),
    "L02": ("This is Alt-Credit Engine: a consent-first, glass-box credit engine for India's thin-file borrowers.",
            "Alt-Credit Engine: consent-first, glass-box credit for thin-file Bharat."),
    # S2 onboarding
    "L03": ("Meet Ravi. He runs a vegetable stall and has no CIBIL score, so instead of a rejection, he is routed to alternate scoring.",
            "No CIBIL score? Routed to alternate scoring, not rejected."),
    "L04": ("He describes his business in Hindi. An LLM turns it into a structured profile, which Ravi confirms, and his Udyam registration is checked.",
            "Hindi description → LLM business profile, confirmed by Ravi. Udyam verified."),
    # S3 consent
    "L05": ("Nothing is collected without consent. Ravi picks each source: location stability, merchant ratings and UPI volumes, phone bills, e-commerce, and bank cash flow.",
            "Granular consent per source: location, merchant ratings, phone bills, e-commerce, cash flow."),
    "L06": ("Every payload is stored AES-256 encrypted. Then Ravi switches the app to Hindi.",
            "Every payload AES-256-GCM encrypted at rest."),
    # S4 assessment
    "L07": ("The psychometric assessment speaks his language, read aloud by an Indian AI voice.",
            "Psychometric assessment, read aloud in Hindi by Sarvam AI voice."),
    "L08": ("Ten behavioural traits, answered with a single tap.",
            "10 behavioural traits, one tap each."),
    "L09": ("Open questions use our built-in Hindi keyboard, so any budget phone works. If the AI services go down, a deterministic fallback takes over.",
            "Built-in Hindi keyboard: works on any budget phone. Offline fallback if AI is down."),
    # S5 result
    "L10": ("Ravi gets a score from 300 to 900. It's strong, but our models don't fully agree, so instead of auto-deciding, it goes to a human.",
            "300–900 score. Models disagree → routed to a human, never a silent decision."),
    "L11": ("And it reads in English, Hindi or Bengali, with plain-language reasons.",
            "Result in English, Hindi or Bengali, with plain-language reasons."),
    # S7 explainer
    "L12": ("Under the hood, each consented source arrives encrypted and becomes model features, from econometric cash-flow tests to behavioural signals.",
            "Encrypted alt-data → econometric + statistical features."),
    "L13": ("Our model is a glass-box Explainable Boosting Machine. Base points, plus every feature's points, equals the score. Exactly. No black box.",
            "Glass-box EBM: base points + Σ feature points = score. Exactly."),
    "L14": ("Now let's try to game it. Maximum income, zero missed payments, perfect psychometrics. Each number looks great.",
            "Red-team: max income, zero delays, perfect psychometrics."),
    "L15": ("But the anomaly gate sees the combination is hundreds of times beyond anything real. Sent to review, not approved.",
            "Anomaly gate: combination is 600× beyond normal → REVIEW, not approve."),
    # S8 dashboard
    "L16": ("This is the bank's view. Ravi's profile across seven facets: phone bills, spending, location, cash flow, psychometrics, merchant velocity, and business credentials.",
            "Bank view: 7 facets from the alternative data sources."),
    "L17": ("Each curve is the model itself, auditable by a regulator. And a fairness monitor checks the eighty percent rule across gender, geography and social category.",
            "Shape functions = the model itself. 80% fairness rule monitored."),
    "L18": ("A loan officer reviews Ravi's file, and signs the decision letter.",
            "Human-in-the-loop: officer reviews and signs the letter."),
    # S9 borrower letter + privacy
    "L19": ("It reaches Ravi instantly, in Hindi.",
            "Signed letter delivered to Ravi, in Hindi."),
    "L20": ("And consent stays revocable. Withdrawing a source masks it from the model, and DPDP erasure deletes his data entirely.",
            "Revoke any source anytime. DPDP right to erasure."),
    # S10 closing
    "L21": ("Identity and bureau checks are simulated here; scoring, consent, encryption and voice are live. Alt-Credit Engine: credit for the last user.",
            "Simulated: eKYC & bureau. Live: scoring, consent, encryption, voice."),
}

# Which problem-statement / Code Relay item each scene demonstrates (on-screen chip).
CHIPS = {
    "S2": "No credit history needed",
    "S3": "Consent-based data flow · Privacy & encryption",
    "S4": "Questionnaire / psychometric risk · Inclusive access",
    "S5": "Human oversight · Vernacular output",
    "S7": "Psychometric & behavioural risk model · Auditability",
    "S8": "Alt-data facets · Fairness · Officer sign-off",
    "S9": "Consent revocation · DPDP erasure",
}
