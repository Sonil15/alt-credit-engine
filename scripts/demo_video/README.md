# Demo video build (Finance Next Hackathon 2026)

Builds the 1080p, under-3-minute demo video from the live local app (output: `video/out/alt_credit_demo.mp4`).
The narration in `script.py` is still the previous cut; replace it with the lines in
the Finance Next video script in the team's local notes (`team_notes/VIDEO_SCRIPT.md`, not tracked) once that script is final.

- `script.py`: narration lines, captions, problem-statement chips (edit here).
- `narrate.py`: Sarvam bulbul:v3 voiceover (`PACE=1.15`, narrator `aditya`). Run with `.venv/bin/python` from repo root.
- `record.py`: Playwright + CDP screencast of each scene, paced by narration. Needs a Playwright venv and the app on :8010 (`alt-credit-video` launch config).
- `assemble.py`: overlays, checklist, audio mix, final MP4 (needs ffmpeg).
- `mkacct.sh` / `seed_account.py`: create a fresh demo borrower per take (one application per 30 days).

The scripts still point at a scratch working folder (`S = ...scratchpad`); change those paths before reusing.
Do not restart the server between `record.py borrower` and `record.py letter`: consent state is in-process memory.
