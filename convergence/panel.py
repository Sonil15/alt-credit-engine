"""Champion / challenger agreement gate.

The glass-box EBM is the *champion*, it makes the decision and supplies the
explanation. CatBoost and logistic regression are *challengers* that audit the
champion. This is hierarchical, not democratic: challengers never override the
champion, they only signal confidence.

  - Models unanimous  -> auto-decision allowed (high confidence).
  - Models disagree    -> the disagreement IS the signal: route to manual REVIEW.

Disagreement is measured on the decision *band* (the same APPROVE/REVIEW/REJECT
cutoffs the score engine uses), not on raw PD, because two models can differ on PD
yet still agree on the action, and the action is what matters.
"""

from __future__ import annotations

import numpy as np

from convergence.scorecard import pd_to_credit_score

# Score cutoffs for the decision band. Single source of truth for the score engine.
# Tuned to the honestly-calibrated + temperature-scaled EBM champion: prior
# correction recenters PDs on the real base rate and temperature scaling spreads
# them across the band (calibrated PDs run ~1-14%, scores ~560-810). Against that
# spread, 720/560 reserves auto-approval for the clearly-safe (PD ~2% or lower; the
# live split is reported on the model card and PITCH.md), the borderline-good
# (score 560-719) get a human look rather than an instant lend, and only the
# genuinely weak are rejected -- instead of piling the whole portfolio into one
# band. The agreement gate demotes an approval to
# review only on a hard APPROVE-vs-REJECT conflict, not on adjacent-band scatter,
# so a champion approval survives a merely-more-conservative challenger.
APPROVE_SCORE = 720
REVIEW_SCORE = 560



def decision_thresholds() -> dict[str, int]:
    """Expose score cutoffs for APIs, model cards, and the dashboard."""
    return {"approve_score": APPROVE_SCORE, "review_score": REVIEW_SCORE}


def decision_thresholds_with_pd() -> dict[str, float]:
    """Score cutoffs plus the PD each one corresponds to on the scorecard."""
    return {
        **decision_thresholds(),
        "approve_pd_max": round(pd_cutoff_for_score(APPROVE_SCORE), 4),
        "review_pd_max": round(pd_cutoff_for_score(REVIEW_SCORE), 4),
    }


def pd_cutoff_for_score(score: int) -> float:
    """PD at or below this value maps to ``score`` on the PDO scorecard."""
    from convergence.scorecard import PDO_FACTOR, SCORE_OFFSET, log_odds_to_pd

    log_odds = (SCORE_OFFSET - score) / PDO_FACTOR
    return log_odds_to_pd(log_odds)


def band_from_pd(probability_of_default: float) -> str:
    """Map a model's PD to its standalone decision band (no red-flags / confidence)."""
    score = pd_to_credit_score(probability_of_default)
    if score >= APPROVE_SCORE:
        return "APPROVE"
    if score >= REVIEW_SCORE:
        return "REVIEW"
    return "REJECT"


def compute_agreement(
    champion_pd: float,
    challenger_pds: dict[str, float],
    *,
    champion_name: str = "ebm",
) -> dict:
    """Compare the champion's band against every challenger's band.

    Returns a JSON-friendly panel report: each model's PD + band, whether the panel
    is unanimous, the share agreeing with the champion, PD dispersion, and whether
    there is a hard APPROVE-vs-REJECT conflict.
    """
    champion_band = band_from_pd(champion_pd)

    challengers = [
        {"name": name, "pd": round(float(pd_val), 4), "band": band_from_pd(pd_val)}
        for name, pd_val in challenger_pds.items()
    ]

    all_bands = [champion_band] + [c["band"] for c in challengers]
    all_pds = [float(champion_pd)] + [float(p) for p in challenger_pds.values()]
    n_models = len(all_bands)

    unanimous = len(set(all_bands)) == 1
    agree_with_champion = sum(1 for b in all_bands if b == champion_band)
    hard_conflict = "APPROVE" in all_bands and "REJECT" in all_bands

    return {
        "champion": {"name": champion_name, "pd": round(float(champion_pd), 4), "band": champion_band},
        "challengers": challengers,
        "unanimous": unanimous,
        "hard_conflict": hard_conflict,
        "n_models": n_models,
        "agreement_pct": round(100.0 * agree_with_champion / n_models, 1),
        "pd_dispersion": round(float(np.std(all_pds)), 4),
        "pd_min": round(float(np.min(all_pds)), 4),
        "pd_max": round(float(np.max(all_pds)), 4),
    }
