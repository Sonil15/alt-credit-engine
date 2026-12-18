"""What-if coach: the shortest realistic path from REJECT/REVIEW to APPROVE.

The champion EBM is purely additive (``interactions=0``), so changing one feature
changes exactly one term of the score. The coach never estimates that change: it
re-runs the real scoring pipeline (champion, challenger panel, conformal, OOD and
affordability gates, red flags) on an adjusted feature vector and reports what the
engine actually returns.

Guardrails:
- Only behaviour a borrower can change is ever suggested (``ACTIONABLE_FEATURES``):
  bill timeliness, a balance buffer, spending and cash-flow stability, paying small
  dues and utilities regularly, and putting real business activity on record (UPI QR
  sales, recorded input purchases and mandi sales). Never income, fixed traits,
  protected attributes or psychometric answers.
- A feature is only moved in its risk-safe direction (the direction of its monotonic
  constraint, ``FEATURE_META[...]["direction"]``) and only as far as a typical peer in
  the borrower's own cohort already is (cohort median). If no path exists at that
  level, the coach retries at a "strong peer" level (cohort 75th percentile in the
  helpful direction) and says so.
- Features the borrower didn't share (missing or revoked), or that the result page
  doesn't show for their cohort, are never suggested.
- Every step is re-scored through all gates, so the coach never promises an
  approval the engine wouldn't give; if a gate still holds the case, it says which.
"""

from __future__ import annotations

from typing import Any, Callable

import numpy as np
import pandas as pd

from convergence.feature_meta import FEATURE_META
from convergence.panel import APPROVE_SCORE
from core.json_utils import safe_float

ACTIONABLE_FEATURES: tuple[str, ...] = (
    "avg_days_late",
    "missed_payments_count",
    "sms_bill_delay",
    "resilience_coefficient",
    "trend_slope",
    "monthly_spend_volatility",
    "cashflow_volatility",
    "cash_burn_rate",
    "small_dues_payment_promptness",
    "utility_payment_consistency",
    "upi_spend_consistency",
    "grocery_spend_stability",
    # Making real business activity visible (not earning more): a vendor taking sales
    # through their UPI QR, a farmer buying inputs and selling through recorded channels.
    "daily_transaction_count",
    "input_purchase_consistency",
    "enam_receipt_volume",
)

# Whole-number features: a target of 2.5 missed payments means "2".
_COUNT_FEATURES = {"missed_payments_count", "daily_transaction_count"}

OUTCOME_RANK = {"REJECT": 0, "REVIEW": 1, "APPROVE": 2}
MAX_STEPS = 4
PEER_LEVELS: tuple[tuple[str, float], ...] = (("typical", 0.50), ("strong", 0.75))

RescoreFn = Callable[[pd.DataFrame], dict[str, Any]]


def _outcome(payload: dict[str, Any]) -> str:
    return str(payload.get("final_outcome") or payload.get("decision") or "REJECT")


def _rank(payload: dict[str, Any]) -> tuple[int, int]:
    return OUTCOME_RANK.get(_outcome(payload), 0), int(payload.get("credit_score") or 0)


def blocking_gate(payload: dict[str, Any]) -> str | None:
    """Which safety gate keeps a high enough score out of APPROVE, if any."""
    if _outcome(payload) == "APPROVE":
        return None
    if payload.get("auto_reject"):
        return "red_flag"
    if (payload.get("funding_gap") or {}).get("gated"):
        return "affordability"
    for reason in payload.get("reason_codes") or []:
        if "Anomaly abstention" in reason:
            return "anomaly"
        if "Conformal abstention" in reason:
            return "conformal"
        if "Model panel disagreement" in reason:
            return "panel"
    if payload.get("thin_file"):
        return "thin_file"
    return "confidence" if int(payload.get("credit_score") or 0) >= APPROVE_SCORE else None


def _peer_target(feature: str, values: pd.Series, level: float) -> float | None:
    """Cohort value a peer at ``level`` already shows, in the helpful direction."""
    clean = pd.to_numeric(values, errors="coerce").dropna()
    if clean.empty:
        return None
    direction = FEATURE_META.get(feature, {}).get("direction")
    if direction == "high":
        target = float(clean.quantile(level))
    elif direction == "low":
        target = float(clean.quantile(1.0 - level))
    else:
        return None
    if feature in _COUNT_FEATURES:
        target = float(np.floor(target) if direction == "low" else np.ceil(target))
    return target


def _improves(feature: str, current: float, target: float) -> bool:
    direction = FEATURE_META.get(feature, {}).get("direction")
    if direction == "high":
        return target > current + 1e-9
    if direction == "low":
        return target < current - 1e-9
    return False


def eligible_features(user_row: pd.Series, excluded: set[str]) -> list[str]:
    """Actionable features the borrower actually shared and can see on their page."""
    out = []
    for feat in ACTIONABLE_FEATURES:
        if feat in excluded or feat not in user_row.index:
            continue
        value = user_row.get(feat)
        if value is None or (isinstance(value, float) and np.isnan(value)) or pd.isna(value):
            continue
        out.append(feat)
    return out


def _search(
    base_wide: pd.DataFrame,
    base_payload: dict[str, Any],
    targets: dict[str, float],
    rescore: RescoreFn,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Greedy: at each step take the change that most improves (outcome, score)."""
    current_wide = base_wide.copy()
    current = base_payload
    remaining = dict(targets)
    steps: list[dict[str, Any]] = []
    while remaining and len(steps) < MAX_STEPS and _outcome(current) != "APPROVE":
        best: tuple[tuple[int, int], str, pd.DataFrame, dict[str, Any]] | None = None
        for feat, target in remaining.items():
            trial = current_wide.copy()
            trial[feat] = float(target)
            payload = rescore(trial)
            key = _rank(payload)
            if best is None or key > best[0]:
                best = (key, feat, trial, payload)
        if best is None or best[0] <= _rank(current):
            break  # nothing left moves the score or the outcome
        _, feat, trial, payload = best
        meta = FEATURE_META.get(feat, {})
        steps.append(
            {
                "feature": feat,
                "label": meta.get("label", feat),
                "fmt": meta.get("fmt", "number"),
                "direction": meta.get("direction"),
                "from_value": safe_float(current_wide.iloc[0][feat]),
                "to_value": float(remaining[feat]),
                "points": int(payload.get("credit_score") or 0) - int(current.get("credit_score") or 0),
                "score_after": int(payload.get("credit_score") or 0),
                "outcome_after": _outcome(payload),
                # True when this step clears a hard policy rule (e.g. the salaried
                # missed-payments veto): the jump is a rule lifting, not model points.
                "lifts_red_flag": bool(current.get("auto_reject")) and not payload.get("auto_reject"),
            }
        )
        current_wide, current = trial, payload
        remaining.pop(feat)
    return steps, current


def build_coach(
    *,
    user_wide: pd.DataFrame,
    base_payload: dict[str, Any],
    cohort_values: pd.DataFrame,
    excluded_features: set[str],
    rescore: RescoreFn,
) -> dict[str, Any]:
    """Return the coach block for a scored borrower.

    ``user_wide``: the one-row feature frame exactly as it was scored (overrides and
    consent masking already applied). ``cohort_values``: feature rows of every scored
    borrower in the same cohort. ``rescore``: runs the full pipeline on a one-row
    frame and returns the score payload.
    """
    start = {
        "score": int(base_payload.get("credit_score") or 0),
        "outcome": _outcome(base_payload),
    }
    block: dict[str, Any] = {
        "available": False,
        "current": start,
        "approve_score": APPROVE_SCORE,
        "steps": [],
    }
    if start["outcome"] == "APPROVE":
        block["reason"] = "already_approved"
        return block

    user_row = user_wide.iloc[0]
    features = eligible_features(user_row, excluded_features)
    if not features:
        block["reason"] = "no_actionable_data"
        return block

    best_steps: list[dict[str, Any]] = []
    best_final = base_payload
    best_level = PEER_LEVELS[0][0]
    for level_name, level in PEER_LEVELS:
        targets: dict[str, float] = {}
        for feat in features:
            target = _peer_target(feat, cohort_values[feat] if feat in cohort_values else pd.Series(dtype=float), level)
            if target is not None and _improves(feat, safe_float(user_row[feat]), target):
                targets[feat] = target
        if not targets:
            continue
        steps, final = _search(user_wide, base_payload, targets, rescore)
        if steps and (not best_steps or _rank(final) > _rank(best_final)):
            best_steps, best_final, best_level = steps, final, level_name
        if _outcome(final) == "APPROVE":
            break

    if not best_steps:
        block["reason"] = "already_at_peer_level"
        return block

    milestones = {}
    for step in best_steps:
        milestones.setdefault(step["outcome_after"], step["feature"])

    block.update(
        {
            "available": True,
            "peer_level": best_level,
            "steps": best_steps,
            "final": {
                "score": int(best_final.get("credit_score") or 0),
                "outcome": _outcome(best_final),
                "blocked_by": blocking_gate(best_final),
            },
            "reaches_approve": _outcome(best_final) == "APPROVE",
            "reaches_review": OUTCOME_RANK.get(_outcome(best_final), 0) >= OUTCOME_RANK["REVIEW"],
            "first_reaches": milestones,
            "method": "re-scored through the full engine (EBM, panel, conformal, OOD, affordability)",
        }
    )
    return block
