# Shareable static build

Turns the FastAPI app into a self-contained static site that can be handed to
someone as a link (a published Claude artifact, or any static host). Every page
is the real frontend; every number, reason code, letter and audit trail is real
output captured from a local run of the engine. The model itself stays
server-side, so the shared build replays captured responses instead of scoring
live.

## Rebuild

1. Start the app (its own port, so it does not collide with anything on 8000):

   ```bash
   USE_SQLITE=true AUTO_SEED_ON_STARTUP=true SIMULATE_ALL_FACETS=true \
     .venv/bin/uvicorn api.main:app --port 8010
   ```

   `SIMULATE_ALL_FACETS` matters: without it there are no telecom/e-commerce/geo
   facets to capture, and consent gating has nothing to gate.

2. Capture fixtures (a few minutes; the audit trails score a borrower each):

   ```bash
   .venv/bin/python scripts/share_build/capture_fixtures.py \
     --base http://localhost:8010 --out /tmp/share_fixtures
   ```

3. Build the site:

   ```bash
   .venv/bin/python scripts/share_build/build_share_site.py \
     --fixtures /tmp/share_fixtures --out /tmp/share_site
   ```

4. Check it locally, then publish `/tmp/share_site` (entry page `index.html`).

   ```bash
   cd /tmp/share_site && python3 -m http.server 8020
   ```

## What the shared build does and does not do

Works end to end: the LOS dashboard (portfolio, fairness monitor, borrower
lookup, model panel, lending offer), the decision-letter queue with officer
sign-off, the E2E score explainer across all six cohorts with the gamed-applicant
toggle, registration and sign-in, onboarding, the AA consent gateway with
per-scope revoke and erasure, the tri-lingual psychometric assessment, and the
borrower result page with its decision letter in English, Hindi and Bengali.
Officer sign-off in the dashboard releases the letter on the borrower page, and
revoking a scope marks that facet withheld and gates the decision.

Server-only, so it degrades honestly rather than pretending: scoring a borrower
who is not in the captured set, retraining, the LLM business-profile parse (the
page's own offline keyword extractor runs instead, labelled as such), and
server speech synthesis/transcription (pages fall back to browser speech).

Sign-in accepts any credentials and maps to one captured demo borrower; demo
state (sign-off, consent revocations, assessment progress) lives in each
visitor's own `localStorage`, so visitors never affect one another.

`static/share_shim.js` is the whole emulation layer: it intercepts `fetch` and
answers the app's own routes from `fx/`.
