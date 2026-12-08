"""Generate narration WAVs with Sarvam bulbul:v3. Run with the project venv from the repo root."""
import base64, json, os, sys, subprocess
from pathlib import Path
import httpx
from dotenv import load_dotenv

V = Path(__file__).parent
sys.path.insert(0, str(V))
from script import LINES  # noqa

load_dotenv(os.path.join(os.getcwd(), ".env"))
KEY = os.environ["SARVAM_API_KEY"]
SPEAKER = os.environ.get("NARRATOR", "aditya")
PACE = float(os.environ.get("PACE", "1.0"))
out = V / "audio"; out.mkdir(exist_ok=True)
only = set(sys.argv[1:])
durs = {}
for lid, (text, _) in LINES.items():
    p = out / f"{lid}.wav"
    if (not only and not p.exists()) or lid in only:
        body = {"text": text, "target_language_code": "en-IN", "speaker": SPEAKER, "model": "bulbul:v3", "pace": PACE}
        r = httpx.post("https://api.sarvam.ai/text-to-speech", headers={"api-subscription-key": KEY}, json=body, timeout=60)
        if r.status_code >= 400:
            sys.exit(f"{lid}: {r.status_code} {r.text[:300]}")
        p.write_bytes(b"".join(base64.b64decode(c) for c in r.json()["audios"]))
    d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]))
    durs[lid] = round(d, 3)
(V / "durations.json").write_text(json.dumps(durs, indent=1))
print(json.dumps(durs), "total", round(sum(durs.values()), 1))
