# Demo video build (Round 1)

Rebuilds `Alt_Credit_Engine_Demo_Bubbleguppies.mp4` (1080p, <3:00) from the live local app.

- `script.py`: narration lines, captions, problem-statement chips (edit here).
- `narrate.py`: Sarvam bulbul:v3 voiceover (`PACE=1.15`, narrator `aditya`). Run with `.venv/bin/python` from repo root.
- `record.py`: Playwright + CDP screencast of each scene, paced by narration. Needs a Playwright venv and the app on :8010 (`alt-credit-video` launch config).
- `assemble.py`: overlays, checklist, audio mix, final MP4 (needs ffmpeg).
- `mkacct.sh` / `seed_account.py`: create a fresh demo borrower per take (one application per 30 days).

The scripts still point at a scratch working folder (`S = ...scratchpad`); change those paths before reusing.
Do not restart the server between `record.py borrower` and `record.py letter`: consent state is in-process memory.
