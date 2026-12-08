"""Record the demo scenes with a CDP screencast, paced by narration durations.

Usage: pwenv/bin/python -I video/record.py <account_login> [scene ...]
Scenes: borrower (S2-S5), explainer (S7), dashboard (S8), letter (S9)
Output: video/scenes/<scene>/{frames/*.jpg, frames.json, events.json}
"""
import asyncio, base64, json, random, sys, time
from pathlib import Path
from playwright.async_api import async_playwright

V = Path(__file__).parent
S = V.parent
BASE = "http://localhost:8010"
CHROME = str(Path.home() / "Library/Caches/ms-playwright/chromium-1248/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing")
DUR = json.loads((V / "durations.json").read_text())
ACCT = json.loads((S / f"acct_{sys.argv[1]}.json").read_text())
STATE = V / f"state_{sys.argv[1]}.json"
GAP = 0.35  # pause after each narration line

PHONE = dict(viewport={"width": 430, "height": 932}, device_scale_factor=2)
DESK = dict(viewport={"width": 1440, "height": 810}, device_scale_factor=4 / 3)

# Injected on every page: fake pointer, ripple, highlight, smooth scroll helpers.
INIT_JS = r"""
(() => {
  const install = () => {
    if (document.getElementById('__ptr')) return;
    const st = document.createElement('style');
    st.textContent = `
      #__ptr{position:fixed;left:-100px;top:-100px;width:22px;height:22px;border-radius:50%;
        background:rgba(245,158,11,.35);border:2px solid #f59e0b;z-index:2147483647;pointer-events:none;
        transform:translate(-50%,-50%);transition:opacity .4s,left .45s cubic-bezier(.4,0,.2,1),top .45s cubic-bezier(.4,0,.2,1);}
      .__rip{position:fixed;width:16px;height:16px;border-radius:50%;border:3px solid #f59e0b;z-index:2147483646;
        pointer-events:none;transform:translate(-50%,-50%);animation:__rip .6s ease-out forwards}
      @keyframes __rip{to{width:70px;height:70px;opacity:0}}
      .__hl{outline:3px solid #f59e0b !important;outline-offset:4px;border-radius:8px;
        box-shadow:0 0 0 8px rgba(245,158,11,.18) !important;transition:outline-color .3s}`;
    document.head.appendChild(st);
    const p = document.createElement('div'); p.id = '__ptr'; document.body.appendChild(p);
  };
  window.__ptrMove = (x, y) => { install(); const p = document.getElementById('__ptr'); p.style.opacity = 1; p.style.left = x + 'px'; p.style.top = y + 'px';
    clearTimeout(window.__ptrT); window.__ptrT = setTimeout(() => { p.style.opacity = 0; }, 1400); };
  window.__ripple = (x, y) => { install(); const r = document.createElement('div'); r.className = '__rip';
    r.style.left = x + 'px'; r.style.top = y + 'px'; document.body.appendChild(r); setTimeout(() => r.remove(), 700); };
  window.__hl = (sel, on) => { const e = typeof sel === 'string' ? document.querySelector(sel) : sel; if (e) e.classList.toggle('__hl', on); };
  const scroller = (el) => { let n = el.parentElement; while (n && n !== document.body) {
      const cs = getComputedStyle(n); if (/(auto|scroll)/.test(cs.overflowY) && n.scrollHeight > n.clientHeight + 5) return n; n = n.parentElement; }
    return document.scrollingElement; };
  window.__smooth = (sel, offset, ms) => new Promise(res => {
    const el = document.querySelector(sel); if (!el) return res(false);
    const sc = scroller(el); const isDoc = sc === document.scrollingElement;
    const top0 = sc.scrollTop; const rect = el.getBoundingClientRect();
    const base = isDoc ? 0 : sc.getBoundingClientRect().top;
    let target = top0 + rect.top - base - offset; target = Math.max(0, Math.min(target, sc.scrollHeight - sc.clientHeight));
    const t0 = performance.now(); const ease = t => t < .5 ? 2*t*t : 1 - Math.pow(-2*t + 2, 2) / 2;
    const step = now => { const k = Math.min(1, (now - t0) / ms); sc.scrollTop = top0 + (target - top0) * ease(k);
      if (k < 1) requestAnimationFrame(step); else res(true); };
    requestAnimationFrame(step); });
  if (document.readyState !== 'loading') install(); else document.addEventListener('DOMContentLoaded', install);
})();
"""


class Rec:
    """CDP screencast recorder + narration/event timeline for one scene."""

    def __init__(self, page, name, size):
        self.page, self.name, self.size = page, name, size
        self.dir = V / "scenes" / name
        (self.dir / "frames").mkdir(parents=True, exist_ok=True)
        for f in (self.dir / "frames").glob("*.jpg"):
            f.unlink()
        self.frames, self.events, self.n = [], [], 0
        self.line_end = 0.0

    async def start(self):
        self.cdp = await self.page.context.new_cdp_session(self.page)
        self.cdp.on("Page.screencastFrame", lambda e: asyncio.ensure_future(self._frame(e)))
        await self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92,
                            "maxWidth": self.size[0], "maxHeight": self.size[1], "everyNthFrame": 1})
        await asyncio.sleep(0.3)
        self.t0 = time.time()
        # force a first frame
        await self.page.evaluate("window.__ptrMove && window.__ptrMove(-100,-100)")

    async def _frame(self, e):
        self.n += 1
        fn = f"{self.n:05d}.jpg"
        (self.dir / "frames" / fn).write_bytes(base64.b64decode(e["data"]))
        self.frames.append((e["metadata"]["timestamp"], fn))
        try:
            await self.cdp.send("Page.screencastFrameAck", {"sessionId": e["sessionId"]})
        except Exception:
            pass

    def t(self):
        return time.time() - self.t0

    def mark(self, label, **kw):
        self.events.append(dict(t=round(self.t(), 3), label=label, **kw))

    def say(self, lid):
        """Start narration line now (logged); returns immediately."""
        self.mark("line", id=lid)
        self.line_end = time.time() + DUR[lid] + GAP

    async def done(self, extra=0.0):
        """Wait until the current narration line (plus extra) has finished."""
        wait = self.line_end + extra - time.time()
        if wait > 0:
            await asyncio.sleep(wait)

    async def stop(self, tail=0.3):
        await asyncio.sleep(tail)
        t_end = time.time()
        await self.cdp.send("Page.stopScreencast")
        await asyncio.sleep(0.3)
        meta = dict(t0=self.t0, t_end=t_end, size=self.size,
                    frames=sorted(self.frames), events=self.events)
        (self.dir / "timeline.json").write_text(json.dumps(meta, indent=1))
        print(f"[{self.name}] {len(self.frames)} frames, {t_end - self.t0:.1f}s, events={[(e['label'], e.get('id'), e['t']) for e in self.events]}")


async def tap(page, sel, pause=0.25, nth=0, move=0.5):
    loc = page.locator(sel).nth(nth)
    await loc.scroll_into_view_if_needed()
    box = await loc.bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    await page.evaluate(f"window.__ptrMove({x},{y})")
    await asyncio.sleep(move)
    await page.evaluate(f"window.__ripple({x},{y})")
    await loc.click()
    await asyncio.sleep(pause)


async def smooth(page, sel, offset=90, ms=900):
    await page.evaluate(f"window.__smooth({json.dumps(sel)}, {offset}, {ms})")
    await asyncio.sleep(ms / 1000 + 0.1)


async def hl(page, sel, on=True):
    await page.evaluate(f"window.__hl({json.dumps(sel)}, {str(on).lower()})")


async def type_slow(page, sel, text, total=2.5):
    await page.fill(sel, "")
    loc = page.locator(sel)
    chunks = max(1, len(text) // 3)
    step = total / chunks
    cur = ""
    for i in range(0, len(text), 3):
        cur = text[: i + 3]
        await loc.fill(cur)
        await asyncio.sleep(step)


async def login_ctx(browser, opts, lang):
    ctx = await browser.new_context(**opts)
    await ctx.add_init_script(INIT_JS)
    page = await ctx.new_page()
    await page.goto(BASE + "/login")
    await page.evaluate("([l,p]) => Auth.login(l,p)", [ACCT["login_id"], ACCT["password"]])
    await page.evaluate(f"localStorage.setItem('altcredit_lang','{lang}'); localStorage.setItem('altcredit_tts_server','1')")
    return ctx, page


# ---------------------------------------------------------------- scenes

async def scene_borrower(browser):
    ctx, page = await login_ctx(browser, PHONE, "en")
    tts = []

    async def on_resp(resp):
        if resp.url.endswith("/speech/synthesize") and resp.ok:
            body = await resp.body()
            tts.append((time.time(), body, resp.request.post_data or ""))
    page.on("response", lambda r: asyncio.ensure_future(on_resp(r)))

    await page.goto(BASE + "/apply")
    await page.wait_for_timeout(1200)

    # ---- S2 onboarding
    r = Rec(page, "S2", (860, 1864)); await r.start()
    r.say("L03")
    await asyncio.sleep(2.2)
    await tap(page, "text=Start New Application")
    await page.wait_for_url("**/onboard**"); await page.wait_for_timeout(700)
    await tap(page, "#cohort-select")
    await page.select_option("#cohort-select", "Vendor"); await asyncio.sleep(0.4)
    await page.fill("#amount-input", "50000")
    await r.done()
    r.say("L04")
    await smooth(page, "#business-text", 160, 700)
    await type_slow(page, "#business-text", "मैं भुवनेश्वर बाज़ार में 6 साल से सब्ज़ी की दुकान चलाता हूँ। महीने में लगभग 25 हज़ार कमाता हूँ, त्योहारों में ज़्यादा। मेरी पत्नी दुकान पर मदद करती है।", 2.2)
    await tap(page, "#analyze-btn")
    await page.wait_for_selector("#extracted-panel", state="visible", timeout=30000)
    r.mark("extract", method=await page.inner_text("#extracted-method"))
    await smooth(page, "#extracted-panel", 40, 800)
    await hl(page, "#extracted-panel"); await asyncio.sleep(1.4); await hl(page, "#extracted-panel", False)
    await smooth(page, "#udyam-input", 200, 500)
    await page.fill("#udyam-input", f"UDYAM-OD-19-{random.randint(1000000, 9999999)}")
    await tap(page, "#udyam-verify-btn", 0.9)
    await r.done()
    await r.stop(0.1)

    # ---- S3 consent
    await tap(page, ".continue-btn")
    await page.wait_for_url("**/consent**", timeout=20000); await page.wait_for_timeout(1000)
    r = Rec(page, "S3", (860, 1864)); await r.start()
    r.say("L05")
    await asyncio.sleep(0.6)
    await smooth(page, "#li-geo", 120, 700); await hl(page, "#li-geo"); await asyncio.sleep(1.0); await hl(page, "#li-geo", False)
    await hl(page, "#li-vendor"); await asyncio.sleep(1.4); await hl(page, "#li-vendor", False)
    for s in ["telecom", "ecommerce", "cashflow"]:
        await tap(page, f"#scope-{s}", 0.5)
    await r.done()
    r.say("L06")
    await tap(page, "button:has-text('Grant Consent')", 1.0)
    await hl(page, "#consent-id-display"); await asyncio.sleep(1.6); await hl(page, "#consent-id-display", False)
    await tap(page, "#language-selector-root button:has-text('हिन्दी')", 0.6)
    await r.done()
    await r.stop(0.1)

    # ---- S4 assessment
    await tap(page, "#step2 .btn-primary")
    await page.wait_for_url("**/assessment**"); await page.wait_for_timeout(1500)
    r = Rec(page, "S4", (860, 1864)); await r.start()
    r.say("L07")
    await asyncio.sleep(0.8)
    await hl(page, "#tts-toggle"); await asyncio.sleep(1.0); await hl(page, "#tts-toggle", False)
    await tap(page, "#start-btn")
    await page.wait_for_selector("#begin-bar:not(.hidden)", timeout=30000)
    await r.done()
    r.mark("hindi_voice")          # Hindi greeting audio plays here in the mix
    await asyncio.sleep(5.2)
    await tap(page, "#begin-btn", 0.8)
    r.say("L08")
    for _ in range(12):
        if "hidden" not in (await page.get_attribute("#input-bar", "class")):
            break
        opts = page.locator(".options").last.locator(".opt-btn")
        k = await opts.count()
        if k:
            await tap(page, ".options >> nth=-1 >> .opt-btn", 0.05, nth=k - 1, move=0.25)
        await asyncio.sleep(0.1)
    await r.done()
    r.say("L09")
    await tap(page, "#keyboard-btn", 0.4)
    for key in ["प", "ि", "छ", "ल", "े"]:
        try:
            await tap(page, f"#keyboard-panel button:text-is('{key}')", 0.05)
        except Exception as ex:
            print("key miss", key, ex); break
    await page.fill("#answer-input", "पिछले महीने दुकान का फ्रिज खराब हुआ, मैंने अपनी बचत से 3000 रुपये में ठीक कराया।")
    await asyncio.sleep(0.6)
    await tap(page, "#send-btn", 0.8)
    for _ in range(3):  # clarification loop
        await asyncio.sleep(1.0)
        if "hidden" not in (await page.get_attribute("#processing-panel", "class")) or "/borrower" in page.url:
            break
        if "hidden" not in (await page.get_attribute("#input-bar", "class")):
            await page.fill("#answer-input", "मैंने तुरंत बचत से पैसे दिए और अगले महीने खर्च कम करके बचत वापस भरी।")
            await tap(page, "#send-btn", 0.8)
    await r.done()
    await page.wait_for_url("**/borrower**", timeout=60000)
    await r.stop(0.1)

    # ---- S5 result
    await page.wait_for_selector("#result-section", state="visible", timeout=60000)
    await page.wait_for_timeout(1200)
    r = Rec(page, "S5", (860, 1864)); await r.start()
    r.mark("score", score=await page.inner_text("#score-num"), decision=await page.inner_text("#decision-badge"))
    r.say("L10")
    await smooth(page, ".score-num", 200, 700)
    await hl(page, ".score-num"); await asyncio.sleep(1.8); await hl(page, ".score-num", False)
    for box in ["#review-reason-box", "#funding-gap-box", "#adverse-action-box"]:
        if await page.locator(box).is_visible():
            await smooth(page, box, 220, 900); await hl(page, box); await asyncio.sleep(2.0); await hl(page, box, False)
            break
    await r.done()
    r.say("L11")
    await tap(page, "#language-selector-root button:has-text('English')", 0.8)
    for box in ["#drivers-box", "#reason-box"]:
        if await page.locator(box).is_visible():
            await smooth(page, box, 90, 1000); break
    await r.done()
    await r.stop(0.1)

    # save tts captures + storage for the letter scene
    tdir = V / "scenes" / "S4"
    caps = [dict(t=t - json.loads((tdir / "timeline.json").read_text())["t0"], text=pd[:200], file=f"tts_{i}.wav")
            for i, (t, body, pd) in enumerate(tts)]
    for i, (_, body, _) in enumerate(tts):
        (tdir / f"tts_{i}.wav").write_bytes(body)
    (tdir / "tts.json").write_text(json.dumps(caps, indent=1, ensure_ascii=False))
    await ctx.storage_state(path=str(STATE))
    await ctx.close()


async def scene_explainer(browser):
    ctx = await browser.new_context(**DESK); await ctx.add_init_script(INIT_JS)
    page = await ctx.new_page()
    await page.goto(BASE + "/explanation"); await page.wait_for_timeout(2500)
    await page.select_option("#cohort-select", "Vendor"); await page.wait_for_timeout(3500)
    r = Rec(page, "S7", (1920, 1080)); await r.start()
    r.say("L12")
    await smooth(page, "#vault-tabs", 140, 1200)
    tabs = page.locator("#vault-tabs button, #vault-tabs .vault-tab")
    for i in range(min(3, await tabs.count())):
        await tap(page, "#vault-tabs button, #vault-tabs .vault-tab", 0.6, nth=i)
    await smooth(page, "#step3-feature-table", 160, 1200)
    await r.done()
    r.say("L13")
    await smooth(page, "#step5-formula", 380, 1200)
    await hl(page, "#step5-formula"); await asyncio.sleep(3.0)
    await r.done(); await hl(page, "#step5-formula", False)
    r.say("L14")
    await smooth(page, "#gamed-toggle", 120, 1200)
    await tap(page, "#gamed-toggle", 0.3)
    await page.wait_for_selector("#gamed-banner", state="visible")
    await asyncio.sleep(1.2)
    await hl(page, "#gamed-banner"); await asyncio.sleep(2.0); await hl(page, "#gamed-banner", False)
    await r.done()
    r.say("L15")
    await smooth(page, "#step6-ood-distance", 330, 1200)
    oodbox = "xpath=//*[@id='step6-ood-distance']/ancestor::div[contains(@class,'comp') or contains(@class,'card') or contains(@class,'box')][1]"
    el = await page.query_selector(oodbox)
    if el: await page.evaluate("e => e.classList.add('__hl')", el)
    await asyncio.sleep(2.5)
    await hl(page, "#step6-consensus-verdict"); await asyncio.sleep(1.5)
    await r.done()
    await r.stop(0.2)
    await ctx.close()


async def scene_dashboard(browser):
    ctx = await browser.new_context(**DESK); await ctx.add_init_script(INIT_JS)
    page = await ctx.new_page()
    uid = ACCT["user_id"]
    await page.goto(BASE + f"/dashboard?user_id={uid}")
    await page.wait_for_selector("#dashboard-loader", state="hidden", timeout=120000)
    await page.wait_for_selector("#score-panel", state="visible", timeout=60000)
    await page.wait_for_timeout(2500)
    await page.evaluate("window.scrollTo(0,0)")
    r = Rec(page, "S8", (1920, 1080)); await r.start()
    r.say("L16")
    await asyncio.sleep(0.6)
    await smooth(page, "#score-panel", 80, 1300)
    await asyncio.sleep(1.2)
    await smooth(page, "#facet-radar-container", 140, 1300)
    await hl(page, "#facet-list-container"); await asyncio.sleep(3.0); await hl(page, "#facet-list-container", False)
    await r.done()
    r.say("L17")
    await smooth(page, "#shape-card", 80, 1300)
    btns = page.locator("#shape-viewer button")
    if await btns.count() > 1:
        await tap(page, "#shape-viewer button", 1.2, nth=1)
    await smooth(page, "#fairness-chart", 140, 1300)
    await hl(page, "#fairness-summary"); await asyncio.sleep(1.8); await hl(page, "#fairness-summary", False)
    await r.done()
    r.say("L18")
    await smooth(page, "#letter-queue", 120, 900)
    row = page.locator(f"#letter-queue button[onclick*='{uid}']")
    if await row.count() == 0:
        r.mark("no_letter_row")
    else:
        await tap(page, f"#letter-queue button[onclick*='{uid}']", 1.0)
        await page.wait_for_function("!document.getElementById('letter-preview').textContent.includes('Loading')", timeout=20000)
        await asyncio.sleep(1.2)
        await tap(page, "#letter-modal button:has-text('Review & Sign')", 1.2)
    await r.done(0.4)
    await r.stop(0.2)
    await ctx.close()


async def scene_letter(browser):
    ctx = await browser.new_context(storage_state=str(STATE), **PHONE); await ctx.add_init_script(INIT_JS)
    page = await ctx.new_page()
    await page.goto(BASE + "/borrower")
    await page.evaluate("localStorage.setItem('altcredit_lang','hi')")
    await page.reload()
    await page.wait_for_selector("#result-section", state="visible", timeout=60000)
    await page.wait_for_timeout(1500)
    await page.evaluate("document.querySelector('#letter-card') && document.querySelector('#letter-card').scrollIntoView({block:'start'})")
    await page.wait_for_timeout(600)
    r = Rec(page, "S9", (860, 1864)); await r.start()
    r.say("L19")
    await hl(page, "#letter-body"); await asyncio.sleep(2.0); await hl(page, "#letter-body", False)
    await r.done()
    r.say("L20")
    await smooth(page, "#letter-card", 20, 600)
    await page.goto(BASE + f"/consent?user_id={ACCT['user_id']}")
    await page.wait_for_selector("#scopes-card", state="visible", timeout=20000)
    await page.wait_for_timeout(600)
    await smooth(page, "#scopes-card", 100, 700)
    revoke = page.locator("#scopes-list-container button").first
    if await revoke.count():
        await tap(page, "#scopes-list-container button", 1.2)
    await smooth(page, "#erase-btn", 300, 800)
    await hl(page, "#erase-btn"); await asyncio.sleep(1.2)
    await r.done()
    await r.stop(0.2)
    await ctx.close()


async def main():
    want = sys.argv[2:] or ["borrower", "explainer", "dashboard", "letter"]
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME)
        for name in want:
            await globals()[f"scene_{name}"](b)
        await b.close()

asyncio.run(main())
