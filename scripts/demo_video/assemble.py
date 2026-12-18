"""Compose the final demo video from recorded scenes, narration and overlays.

pwenv/bin/python -I video/assemble.py  ->  video/out/alt_credit_demo.mp4
"""
import asyncio, json, subprocess, sys
from pathlib import Path
from html import escape
from playwright.async_api import async_playwright

V = Path(__file__).parent
sys.path.insert(0, str(V))
from script import LINES, CHIPS  # noqa

OUT = V / "out"; OUT.mkdir(exist_ok=True)
TMP = V / "build"; TMP.mkdir(exist_ok=True)
CHROME = str(Path.home() / "Library/Caches/ms-playwright/chromium-1248/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")
FPS = 30
DUR = {k: float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(V / "audio" / f"{k}.wav")])) for k in LINES}

CHECK = [
    ("phone", "Phone bill payment consistency"),
    ("ecom", "E-commerce purchase behaviour"),
    ("geo", "Geolocation stability"),
    ("quiz", "Questionnaire-based risk"),
    ("merchant", "Merchant ratings"),
    ("cash", "Bank cash-flow patterns"),
    ("other", "Other: Udyam + LLM business profile"),
    ("psy", "Psychometric & behavioural risk model"),
    ("consent", "Consent-based data flow"),
    ("privacy", "Privacy & encryption compliance"),
]
TICKS = {  # cumulative coverage after each scene
    "S2": {"other"},
    "S3": {"phone", "ecom", "geo", "merchant", "cash", "consent", "privacy"},
    "S4": {"quiz", "psy"},
}
SCENES = [  # (scene, layout, step label)
    ("S2", "phone", "1 · Borrower onboarding"),
    ("S3", "phone", "2 · Account Aggregator consent"),
    ("S4", "phone", "3 · Voice-first psychometric assessment"),
    ("S5", "phone", "4 · Borrower result"),
    ("S7", "desk", "5 · Glass-box decision trail"),
    ("S8", "desk", "6 · Bank dashboard & officer sign-off"),
    ("S9", "phone", "7 · Letter delivered · consent stays revocable"),
]

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{width:1920px;height:1080px;font-family:'Inter','Helvetica Neue',Arial,sans-serif;color:#e5e7eb;
 background:radial-gradient(1200px 700px at 15% 20%,#16213a 0%,#0b1220 60%,#080d18 100%);overflow:hidden;position:relative}
.brand{position:absolute;left:830px;top:40px;font-size:20px;letter-spacing:.14em;text-transform:uppercase;color:#94a3b8;font-weight:600}
.brand b{color:#f59e0b}
.phone{position:absolute;left:236px;top:28px;width:497px;height:1024px;border-radius:44px;background:#000;
 box-shadow:0 30px 80px rgba(0,0,0,.55),0 0 0 2px #334155}
.panel{position:absolute;left:830px;top:96px;width:1010px}
.step{font-size:22px;letter-spacing:.12em;text-transform:uppercase;color:#f59e0b;font-weight:700;margin-bottom:22px}
.chip{display:inline-block;border:1.5px solid #f59e0b;color:#fde68a;border-radius:999px;padding:8px 18px;font-size:21px;font-weight:600;margin-bottom:34px;background:rgba(245,158,11,.08)}
.cap{font-size:44px;line-height:1.28;font-weight:700;color:#f8fafc;min-height:230px}
.check{margin-top:30px;border-top:1px solid #1f2a44;padding-top:24px}
.check h4{font-size:18px;letter-spacing:.12em;text-transform:uppercase;color:#64748b;margin-bottom:14px}
.ci{font-size:23px;line-height:1.75;color:#475569;display:flex;gap:14px;align-items:center}
.ci .b{width:24px;height:24px;border-radius:6px;border:2px solid #334155;display:inline-flex;align-items:center;justify-content:center;font-size:16px}
.ci.on{color:#cbd5e1}.ci.on .b{background:#065f46;border-color:#10b981;color:#d1fae5}
.ci.new{color:#fde68a}.ci.new .b{background:#f59e0b;border-color:#f59e0b;color:#111}
.deskframe{position:absolute;left:156px;top:20px;width:1608px;height:908px;border-radius:14px;background:#000;box-shadow:0 20px 60px rgba(0,0,0,.5),0 0 0 2px #334155}
.band{position:absolute;left:160px;right:160px;top:948px;display:flex;gap:28px;align-items:flex-start}
.band .step{margin:6px 0 0;white-space:nowrap;font-size:18px}
.band .cap{font-size:34px;min-height:0;line-height:1.25}
.band .chip{font-size:17px;padding:5px 14px;margin:0;white-space:nowrap}
.card{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;padding:0 160px}
.big{font-size:84px;font-weight:800;line-height:1.08;color:#f8fafc;letter-spacing:-.02em}
.big em{font-style:normal;color:#f59e0b}
.sub{font-size:34px;color:#94a3b8;margin-top:28px;line-height:1.4;max-width:1400px}
.meta{position:absolute;left:160px;bottom:80px;font-size:24px;color:#64748b;line-height:1.6}
.meta b{color:#cbd5e1}
"""


def checklist(done, new):
    rows = []
    for k, label in CHECK:
        cls = "new" if k in new else ("on" if k in done else "")
        rows.append(f'<div class="ci {cls}"><span class="b">{"✓" if cls else ""}</span>{escape(label)}</div>')
    return '<div class="check"><h4>Problem statement coverage</h4>' + "".join(rows) + "</div>"


# Branding for the Finance Next Hackathon 2026 video. Confirm TEAM matches the
# team name registered with the organisers before rendering.
TEAM = "Bubbleguppies"
EVENT = "Finance Next Hackathon 2026"
BRANCH = "finance-next-2026"


def page_phone(step, chip, cap, done, new):
    return (f'<div class="brand">Alt-Credit Engine · <b>Team {escape(TEAM)}</b></div><div class="phone"></div>'
            f'<div class="panel"><div class="step">{escape(step)}</div>'
            + (f'<div class="chip">✓ {escape(chip)}</div>' if chip else "")
            + f'<div class="cap">{escape(cap)}</div>{checklist(done, new)}</div>')


def page_desk(step, chip, cap):
    return (f'<div class="deskframe"></div><div class="band"><div><div class="step">{escape(step)}</div>'
            + (f'<div class="chip" style="margin-top:10px">✓ {escape(chip)}</div>' if chip else "")
            + f'</div><div class="cap">{escape(cap)}</div></div>')


def page_title(state):
    if state == 0:
        return ('<div class="card"><div class="big"><em>400 million</em> Indians<br>have no credit history.</div>'
                '<div class="sub">Street vendors, farmers, gig workers, homemakers, students: not risky, just never measured.</div></div>'
                f'<div class="brand" style="left:160px">{escape(EVENT)} · Financial Inclusion · AI-Powered Finance</div>')
    return ('<div class="card"><div class="big">Alt-Credit <em>Engine</em></div>'
            '<div class="sub">A consent-first, glass-box credit engine that lets thin-file borrowers get a loan digitally, '
            'with no credit history, in English, Hindi or Bengali.</div></div>'
            f'<div class="meta"><b>Team {escape(TEAM)}</b> · IIT Kharagpur<br>{escape(EVENT)}</div>')


def page_close():
    allk = {k for k, _ in CHECK}
    return ('<div class="card" style="padding-right:820px"><div class="big" style="font-size:72px">Credit for the<br><em>last user.</em></div>'
            '<div class="sub" style="font-size:28px">Live in this prototype: scoring, consent, encryption, voice, LLM profiling, officer sign-off.<br>'
            'Simulated: Aadhaar eKYC, DigiLocker, bureau check.</div>'
            f'<div class="sub" style="font-size:26px;color:#cbd5e1;margin-top:34px">alt-credit-engine-finance-next.onrender.com<br>github.com/Sonil15/alt-credit-engine · branch {BRANCH}</div></div>'
            f'<div class="panel" style="left:1180px;top:200px;width:620px">{checklist(allk, set())}</div>'
            f'<div class="brand" style="left:160px">Alt-Credit Engine · <b>Team {escape(TEAM)}</b></div>')


async def render(pages):
    """pages: list of (path, html_body). Renders each to a 1920x1080 PNG."""
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME)
        pg = await b.new_page(viewport={"width": 1920, "height": 1080})
        for path, body in pages:
            await pg.set_content(f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>")
            await pg.screenshot(path=str(path))
        await b.close()


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(" ".join(map(str, cmd))[:400]); print(r.stderr[-2000:]); sys.exit(1)


def scene_plan(scene):
    """Return (frames_with_durations, lines[(out_t, id)], out_duration, extra_audio)."""
    tl = json.loads((V / "scenes" / scene / "timeline.json").read_text())
    t0, t_end = tl["t0"], tl["t_end"]
    frames = [(ts - t0, fn) for ts, fn in tl["frames"] if ts - t0 < t_end - t0]
    lines = [(e["t"], e["id"]) for e in tl["events"] if e["label"] == "line"]
    # Delay any line that would overlap the previous one, freezing the picture meanwhile.
    freezes, out_lines, cur_end, shift = [], [], 0.0, 0.0
    for t, lid in lines:
        start = t + shift
        if start < cur_end + 0.12:
            d = cur_end + 0.12 - start
            freezes.append((t, d)); shift += d; start += d
        out_lines.append((start, lid)); cur_end = start + DUR[lid]
    # frame durations (original clock), first frame covers from 0
    if not frames:
        sys.exit(f"{scene}: no frames")
    frames[0] = (0.0, frames[0][1])
    seg = []
    for i, (t, fn) in enumerate(frames):
        nxt = frames[i + 1][0] if i + 1 < len(frames) else t_end - t0
        seg.append([t, fn, max(0.0, nxt - t)])
    for ft, d in freezes:  # extend the frame visible at ft
        idx = max(i for i, s in enumerate(seg) if s[0] <= ft)
        seg[idx][2] += d
    total = sum(s[2] for s in seg)
    need = cur_end + 0.4
    if total < need:
        seg[-1][2] += need - total; total = need
    extra = []
    if scene == "S4":
        caps = json.loads((V / "scenes" / "S4" / "tts.json").read_text())
        hv = next(e["t"] for e in tl["events"] if e["label"] == "hindi_voice")
        if caps:
            c0 = caps[0]
            t = max(c0["t"], hv)
            t += sum(d for ft, d in freezes if ft <= t)
            extra.append((t, V / "scenes" / "S4" / c0["file"], 5.6))
    return seg, out_lines, total, extra


def build_scene(scene, layout, step):
    seg, lines, total, extra = scene_plan(scene)
    sdir = TMP / scene; sdir.mkdir(exist_ok=True)
    # content video
    lst = sdir / "frames.txt"
    with lst.open("w") as f:
        for _, fn, d in seg:
            f.write(f"file '{(V / 'scenes' / scene / 'frames' / fn).as_posix()}'\nduration {d:.4f}\n")
        f.write(f"file '{(V / 'scenes' / scene / 'frames' / seg[-1][1]).as_posix()}'\n")
    if layout == "phone":
        w, h, x, y = 462, 1000, 253, 40
    else:
        w, h, x, y = 1600, 900, 160, 24
    content = sdir / "content.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
         "-vf", f"scale={w}:{h}:flags=lanczos,fps={FPS},format=yuv420p", "-t", f"{total:.3f}",
         "-c:v", "libx264", "-crf", "14", "-preset", "medium", str(content)])
    return dict(scene=scene, layout=layout, step=step, lines=lines, total=total, extra=extra,
                content=content, xy=(x, y), dir=sdir)


def main():
    built = [build_scene(*s) for s in SCENES]
    # overlay pages per caption
    pages, done = [], set()
    title_png = [TMP / "title0.png", TMP / "title1.png"]
    pages += [(title_png[0], page_title(0)), (title_png[1], page_title(1)), (TMP / "close.png", page_close())]
    for b in built:
        new = TICKS.get(b["scene"], set())
        b["bgs"] = []
        for i, (t, lid) in enumerate(b["lines"]):
            png = b["dir"] / f"bg_{i}.png"
            cap = LINES[lid][1]
            chip = CHIPS.get(b["scene"], "")
            if b["layout"] == "phone":
                show_new = new if i == len(b["lines"]) - 1 or b["scene"] != "S3" or i >= 1 else new
                pages.append((png, page_phone(b["step"], chip, cap, done, show_new)))
            else:
                pages.append((png, page_desk(b["step"], chip, cap)))
            b["bgs"].append(png)
        done = done | new
    asyncio.run(render(pages))

    # title / close timing from narration
    t_title = [DUR["L01"] + 0.2, DUR["L02"] + 0.25]
    t_close = DUR["L21"] + 0.3

    # per-scene composite
    parts, audio_events, clock = [], [], 0.0

    def still(png, dur, name):
        out = TMP / f"{name}.mp4"
        run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", str(png), "-t", f"{dur:.3f}",
             "-vf", f"fps={FPS},format=yuv420p", "-c:v", "libx264", "-crf", "14", "-tune", "stillimage", str(out)])
        return out

    parts.append(still(title_png[0], t_title[0], "p_title0")); audio_events.append((clock + 0.25, V / "audio" / "L01.wav", None)); clock += t_title[0]
    parts.append(still(title_png[1], t_title[1], "p_title1")); audio_events.append((clock + 0.2, V / "audio" / "L02.wav", None)); clock += t_title[1]

    for b in built:
        bl = b["dir"] / "bg.txt"
        starts = [t for t, _ in b["lines"]]
        with bl.open("w") as f:
            for i, png in enumerate(b["bgs"]):
                a = 0.0 if i == 0 else starts[i]
                z = starts[i + 1] if i + 1 < len(starts) else b["total"]
                f.write(f"file '{png.as_posix()}'\nduration {max(0.04, z - a):.4f}\n")
            f.write(f"file '{b['bgs'][-1].as_posix()}'\n")
        out = TMP / f"p_{b['scene']}.mp4"
        x, y = b["xy"]
        run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(bl), "-i", str(b["content"]),
             "-filter_complex", f"[0:v]fps={FPS},format=yuv420p[bg];[bg][1:v]overlay={x}:{y}:shortest=1,format=yuv420p",
             "-t", f"{b['total']:.3f}", "-c:v", "libx264", "-crf", "16", "-preset", "medium", str(out)])
        parts.append(out)
        for t, lid in b["lines"]:
            audio_events.append((clock + t, V / "audio" / f"{lid}.wav", None))
        for t, path, cut in b["extra"]:
            audio_events.append((clock + t, path, cut))
        clock += b["total"]

    parts.append(still(TMP / "close.png", t_close, "p_close")); audio_events.append((clock + 0.3, V / "audio" / "L21.wav", None)); clock += t_close

    # concat video
    cl = TMP / "parts.txt"
    cl.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts))
    video = TMP / "video.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(cl), "-c", "copy", str(video)])

    # audio mix
    inputs, filt, labels = [], [], []
    for i, (t, path, cut) in enumerate(audio_events):
        inputs += ["-i", str(path)]
        chain = f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo"
        if cut:
            chain += f",atrim=0:{cut},afade=t=out:st={cut - 0.6}:d=0.6,volume=0.9"
        chain += f",adelay={int(t * 1000)}|{int(t * 1000)}[a{i}]"
        filt.append(chain); labels.append(f"[a{i}]")
    filt.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:dropout_transition=0,apad,atrim=0:{clock:.3f},loudnorm=I=-15:TP=-1.5:LRA=11[aout]")
    audio = TMP / "audio.m4a"
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(filt), "-map", "[aout]", "-c:a", "aac", "-b:a", "192k", str(audio)])

    final = OUT / "alt_credit_demo.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(audio), "-map", "0:v", "-map", "1:a",
         "-c:v", "copy", "-c:a", "copy", "-movflags", "+faststart", "-shortest", str(final)])
    print("final:", final, f"{clock:.1f}s")
    json.dump(dict(clock=clock, scenes=[(b["scene"], round(b["total"], 2)) for b in built]), open(TMP / "summary.json", "w"))


main()
