#!/usr/bin/env python3
"""Capture real engine output for the shareable static build.

Run the app first (the `alt-credit-demo` launch config, or any uvicorn run with
USE_SQLITE=true AUTO_SEED_ON_STARTUP=true SIMULATE_ALL_FACETS=true), then point
this at it. Every file it writes is a real response from the running engine;
build_share_site.py turns them into the shared site's data layer.

  python scripts/share_build/capture_fixtures.py --base http://localhost:8010 \
      --out /tmp/share_fixtures

Not captured, because they cannot be replayed meaningfully: /auth/register and
/auth/login (the shared build simulates sign-in in the browser), /intake/
business-profile (LLM parse; the shim falls back to keyword extraction) and
/speech/* (the pages fall back to browser speech synthesis).
"""
from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.request
from pathlib import Path

COHORTS = ("Salaried", "GigWorker", "Student", "Vendor", "Farmer", "Homemaker")
LANGS = ("en", "hi", "bn")
RUN_COHORTS = ("Student", "Vendor")
OPEN_ANSWER = {
    "en": "I set aside a little from every payment and keep a record in my notebook.",
    "hi": "मैं हर भुगतान से थोड़ा बचाकर अपनी कॉपी में लिख लेता हूँ।",
    "bn": "আমি প্রতিটি পেমেন্ট থেকে কিছু সঞ্চয় করে খাতায় লিখে রাখি।",
}


class Client:
    def __init__(self, base: str, out: Path):
        self.base = base.rstrip("/")
        self.out = out

    def get_bytes(self, path: str) -> bytes | None:
        try:
            with urllib.request.urlopen(self.base + path, timeout=600) as r:
                return r.read()
        except Exception as exc:  # noqa: BLE001 - a missing fixture is reported, not fatal
            print(f"  ! GET {path}: {exc}")
            return None

    def save(self, path: str, rel: str) -> bytes | None:
        body = self.get_bytes(path)
        if body is None:
            return None
        dest = self.out / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(body)
        return body

    def post(self, path: str, payload: dict) -> dict:
        req = urllib.request.Request(
            self.base + path,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as exc:
            try:
                return {"_http": exc.code, **json.loads(exc.read())}
            except Exception:  # noqa: BLE001
                return {"_http": exc.code}


def capture(base: str, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    c = Client(base, out)

    print("simple endpoints")
    for endpoint, rel in (
        ("/score/portfolio/summary", "score_portfolio_summary.json"),
        ("/score/model/card", "score_model_card.json"),
        ("/score/model/explanations", "score_model_explanations.json"),
        ("/intake/purposes", "intake_purposes.json"),
        ("/speech/config", "speech_config.json"),
        ("/letters/pending", "letters_pending.json"),
        ("/consent/compliance", "consent_compliance.json"),
        ("/auth/captcha", "auth_captcha.json"),
        ("/health", "health.json"),
        ("/openapi.json", "openapi.json"),
    ):
        c.save(endpoint, rel)

    print("full score list (every borrower, full detail)")
    raw = c.save("/score/", "score_list.json")
    scores = json.loads(raw) if raw else []
    ids = [s["user_id"] for s in scores]
    print(f"  {len(ids)} borrowers")

    pending_raw = (out / "letters_pending.json")
    pending = json.loads(pending_raw.read_text()) if pending_raw.exists() else []

    print("decision letters (3 languages each)")
    for row in pending:
        uid = row["user_id"]
        for lang in LANGS:
            c.save(f"/letters/{uid}?lang={lang}", f"letters/{uid}_{lang}.json")

    print("per-borrower consent, authorize and application-limit state")
    for uid in ids[:8] + [r["user_id"] for r in pending]:
        c.save(f"/consent/status/{uid}", f"consent/{uid}.json")
        c.save(f"/assessment/limit?user_id={uid}", f"limit/{uid}.json")
        c.save(f"/consent/authorize?user_id={uid}", f"authorize/{uid}.json")

    print("end-to-end audit trails (cohort x gamed)")
    for cohort in COHORTS:
        for gamed in ("false", "true"):
            c.save(
                f"/score/demo/audit_trail?cohort={cohort}&gamed={gamed}",
                f"audit/{cohort}_{gamed}.json",
            )

    print("psychometric assessment runs")
    for lang in LANGS:
        for cohort in RUN_COHORTS:
            uid = ids[(hash(lang + cohort) % len(ids))] if ids else ""
            start = c.post("/assessment/start", {"user_id": uid, "language": lang, "cohort": cohort})
            if not start.get("session_id"):
                print(f"  ! start failed {lang}/{cohort}: {start}")
                continue
            sid = start["session_id"]
            begin = c.post("/assessment/begin", {"session_id": sid})
            turns, item, guard = [], start.get("item"), 0
            while item and guard < 40:
                guard += 1
                answer = (
                    str(item["options"][0]["value"])
                    if item.get("options")
                    else OPEN_ANSWER[lang]
                )
                resp = c.post(
                    "/assessment/answer",
                    {"session_id": sid, "item_id": item["item_id"], "answer": answer},
                )
                turns.append({"item_id": item["item_id"], "answer_used": answer, "response": resp})
                if resp.get("completed"):
                    break
                item = resp.get("item")
            dest = out / "assessment" / f"{lang}_{cohort}.json"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(json.dumps({"start": start, "begin": begin, "turns": turns}))
            print(f"  {lang}/{cohort}: {len(turns)} turns")

    total = sum(1 for _ in out.rglob("*.json"))
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"captured {total} fixtures, {size/1e6:.1f} MB -> {out}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8010")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    capture(args.base, Path(args.out))


if __name__ == "__main__":
    main()
