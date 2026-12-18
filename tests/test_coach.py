"""What-if coach: guardrails (unit, with a fake additive model) and exactness (real engine)."""

import asyncio

import numpy as np
import pandas as pd
import pytest
from sqlalchemy import select

from convergence.coach import ACTIONABLE_FEATURES, build_coach
from convergence.feature_meta import FEATURE_META
from convergence.score_engine import score_user
from core.database import AsyncSessionLocal
from core.model_cache import init_model_cache
from models.db_models import MLFeature

init_model_cache()

# ---------------------------------------------------------------- unit: fake engine

# Additive toy model in score points per unit of feature (sign follows FEATURE_META).
WEIGHTS = {
    "avg_days_late": -10.0,          # low is good
    "cashflow_volatility": -0.004,   # low is good
    "resilience_coefficient": 80.0,  # high is good
    "monthly_income_mean": 0.01,     # high is good, but NOT actionable
    "conscientiousness": 200.0,      # high is good, but psychometric: never coached
}


def _fake_rescore(row: pd.DataFrame, base: float = 500.0) -> dict:
    score = base + sum(w * np.nan_to_num(float(row.iloc[0][f])) for f, w in WEIGHTS.items())
    score = int(round(score))
    outcome = "APPROVE" if score >= 720 else "REVIEW" if score >= 560 else "REJECT"
    return {"credit_score": score, "final_outcome": outcome, "decision": outcome, "reason_codes": []}


def _user(**overrides) -> pd.DataFrame:
    row = {
        "avg_days_late": 12.0,
        "cashflow_volatility": 30000.0,
        "resilience_coefficient": 0.2,
        "monthly_income_mean": 15000.0,
        "conscientiousness": 0.3,
    }
    row.update(overrides)
    return pd.DataFrame([row])


def _peers() -> pd.DataFrame:
    rng = np.random.default_rng(0)
    return pd.DataFrame(
        {
            "avg_days_late": rng.uniform(0, 8, 50),
            "cashflow_volatility": rng.uniform(5000, 20000, 50),
            "resilience_coefficient": rng.uniform(0.3, 1.0, 50),
            "monthly_income_mean": rng.uniform(20000, 90000, 50),
            "conscientiousness": rng.uniform(0.5, 1.0, 50),
        }
    )


def _coach(user=None, peers=None, excluded=frozenset()):
    user = _user() if user is None else user
    return build_coach(
        user_wide=user,
        base_payload=_fake_rescore(user),
        cohort_values=_peers() if peers is None else peers,
        excluded_features=set(excluded),
        rescore=_fake_rescore,
    )


def test_only_actionable_features_are_suggested():
    coach = _coach()
    assert coach["available"]
    moved = {s["feature"] for s in coach["steps"]}
    assert moved, "expected at least one step"
    assert moved <= set(ACTIONABLE_FEATURES)
    assert "monthly_income_mean" not in moved
    assert "conscientiousness" not in moved


def test_steps_move_in_the_risk_safe_direction_to_a_peer_level():
    peers = _peers()
    for step in _coach(peers=peers)["steps"]:
        direction = FEATURE_META[step["feature"]]["direction"]
        if direction == "low":
            assert step["to_value"] < step["from_value"]
            assert step["to_value"] >= peers[step["feature"]].quantile(0.25) - 1e-9
        else:
            assert step["to_value"] > step["from_value"]
            assert step["to_value"] <= peers[step["feature"]].quantile(0.75) + 1e-9


def test_points_add_up_to_the_final_score():
    coach = _coach()
    total = sum(s["points"] for s in coach["steps"])
    assert coach["current"]["score"] + total == coach["final"]["score"]
    assert coach["steps"][-1]["score_after"] == coach["final"]["score"]


def test_stops_as_soon_as_approve_is_reached():
    coach = _coach()
    outcomes = [s["outcome_after"] for s in coach["steps"]]
    if "APPROVE" in outcomes:
        assert outcomes.index("APPROVE") == len(outcomes) - 1


def test_missing_and_hidden_features_are_never_suggested():
    coach = _coach(user=_user(avg_days_late=np.nan), excluded={"cashflow_volatility"})
    moved = {s["feature"] for s in coach["steps"]}
    assert "avg_days_late" not in moved
    assert "cashflow_volatility" not in moved


def test_already_approved_borrowers_get_no_coach():
    user = _user(avg_days_late=0.0, cashflow_volatility=1000.0, resilience_coefficient=1.0)
    coach = _coach(user=user)
    assert coach["available"] is False
    assert coach["reason"] == "already_approved"


def test_no_step_when_already_better_than_peers():
    user = _user(avg_days_late=0.0, cashflow_volatility=1000.0, resilience_coefficient=1.0, conscientiousness=0.0)
    coach = build_coach(
        user_wide=user,
        base_payload={"credit_score": 600, "final_outcome": "REVIEW"},
        cohort_values=_peers(),
        excluded_features=set(),
        rescore=lambda r: {"credit_score": 600, "final_outcome": "REVIEW"},
    )
    assert coach["available"] is False
    assert coach["reason"] == "already_at_peer_level"


# ------------------------------------------------------------ integration: real engine


async def _non_approved_payloads(limit: int = 12) -> list[dict]:
    async with AsyncSessionLocal() as session:
        rows = await session.execute(
            select(MLFeature.user_id).where(MLFeature.feature_name == "cohort_code").limit(200)
        )
        payloads = []
        for uid in [str(u) for u in rows.scalars().all()]:
            try:
                p = await score_user(session, uid, persist=False, include_coach=True)
            except Exception:
                continue
            if p.get("final_outcome") in ("REVIEW", "REJECT") and (p.get("coach") or {}).get("available"):
                payloads.append(p)
            if len(payloads) >= limit:
                break
        return payloads


@pytest.fixture(scope="module")
def coached():
    payloads = asyncio.run(_non_approved_payloads())
    if not payloads:
        pytest.skip("No seeded non-approved borrowers with a coach path in the test DB")
    return payloads


def test_real_engine_steps_respect_guardrails(coached):
    for p in coached:
        prev = p["credit_score"]
        for step in p["coach"]["steps"]:
            assert step["feature"] in ACTIONABLE_FEATURES
            direction = FEATURE_META[step["feature"]]["direction"]
            if direction == "low":
                assert step["to_value"] < step["from_value"]
            else:
                assert step["to_value"] > step["from_value"]
            assert step["points"] == step["score_after"] - prev
            prev = step["score_after"]
        assert prev == p["coach"]["final"]["score"]


def test_real_engine_final_score_matches_a_fresh_rescore(coached):
    """Applying every suggested change through the public scoring path gives the
    exact score and outcome the coach promised (no estimate, no drift)."""

    async def check():
        async with AsyncSessionLocal() as session:
            for p in coached[:5]:
                overrides = {s["feature"]: s["to_value"] for s in p["coach"]["steps"]}
                fresh = await score_user(session, p["user_id"], persist=False, feature_overrides=overrides)
                assert fresh["credit_score"] == p["coach"]["final"]["score"]
                assert fresh["final_outcome"] == p["coach"]["final"]["outcome"]

    asyncio.run(check())
