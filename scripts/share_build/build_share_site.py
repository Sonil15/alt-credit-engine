#!/usr/bin/env python3
"""Build a self-contained static mirror of the frontend for sharing.

The live site is served by FastAPI, so every page uses absolute routes
(/dashboard, /static/..., /score/...). A shared static build is served from a
subpath with no backend, so this script:

  1. copies frontend/ into a build directory,
  2. rewrites page routes and asset paths to relative .html / static paths,
  3. drops in the captured API fixtures (fx/) and share_shim.js, which answers
     the app's own endpoints from those fixtures,
  4. generates stand-ins for the two FastAPI-only links (/docs, /health).

Fixtures are captured separately against a local run of the real engine; this
script only consumes whatever is already in the fixture directory.

Usage:
  python scripts/share_build/build_share_site.py --fixtures <dir> --out <dir>
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FRONTEND = REPO / "frontend"
HERE = Path(__file__).resolve().parent

# Page routes served by FastAPI -> static file names.
PAGE_ROUTES = {
    "/": "index.html",
    "/dashboard": "dashboard.html",
    "/apply": "apply.html",
    "/consent": "consent.html",
    "/assessment": "assessment.html",
    "/explanation": "explanation.html",
    "/borrower": "borrower.html",
    "/login": "login.html",
    "/register": "register.html",
    "/onboard": "onboard.html",
    "/docs": "docs.html",
    "/consent/compliance": "compliance.html",
    "/health": "fx/health.json",
}

SHIM_TAG = "share_shim.js"


def rewrite(text: str) -> str:
    """Rewrite absolute routes/assets to paths that work from a static subpath."""
    # Assets.
    text = text.replace('href="/static/', 'href="static/')
    text = text.replace('src="/static/', 'src="static/')
    text = text.replace("'/static/", "'static/")
    text = text.replace('"/static/', '"static/')

    # Multi-segment routes first, so /consent/compliance is not caught by /consent.
    for route in ("/consent/compliance", "/docs", "/health"):
        target = PAGE_ROUTES[route]
        text = re.sub(r'href="%s"' % re.escape(route), 'href="%s"' % target, text)

    # Single-segment page routes, only when the route ends there (quote or ?).
    for route, target in PAGE_ROUTES.items():
        if route in ("/", "/consent/compliance", "/docs", "/health"):
            continue
        text = re.sub(
            r"(['\"`])%s(?=['\"`?])" % re.escape(route),
            lambda m, t=target: m.group(1) + t,
            text,
        )

    # Root link / root redirect.
    text = text.replace('href="/"', 'href="index.html"')
    text = text.replace("'/?timeout=true'", "'index.html?timeout=true'")

    # The dashboard ships an unrendered Jinja placeholder as the lookup input's
    # value, so first load takes the single-borrower path and errors out instead
    # of listing the portfolio. Empty value = the intended "list all" path.
    text = text.replace('value="{{ user_id }}"', 'value=""')

    # `next` params are built from location.pathname, which under a static subpath
    # is the whole artifact path; keep only the file name so redirects land right.
    text = text.replace(
        "encodeURIComponent(location.pathname + location.search)",
        "encodeURIComponent(location.pathname.split('/').pop() + location.search)",
    )
    return text


def inject_shim(text: str, route_map: dict, all_scopes: list) -> str:
    """Load the shim before any page script so fetch is patched in time."""
    boot = (
        "<script>window.__SHARE_ROUTE_MAP__=%s;window.__SHARE_ALL_SCOPES__=%s;</script>\n"
        "  <script src=\"static/%s\"></script>\n"
        % (json.dumps(route_map), json.dumps(all_scopes), SHIM_TAG)
    )
    if "<head>" in text:
        return text.replace("<head>", "<head>\n  " + boot, 1)
    return boot + text


def strip_document_shell(text: str) -> str:
    """Flatten a full HTML document into body-level content.

    The artifact host wraps the entry page in its own <!doctype>/<head>/<body>
    skeleton, so the entry file must not carry a second one. Head contents
    (title, stylesheet links, scripts) still work inline in the body, and their
    order relative to the page's own scripts is preserved.
    """
    text = re.sub(r"<!DOCTYPE[^>]*>", "", text, flags=re.I)
    text = re.sub(r"</?html[^>]*>", "", text, flags=re.I)
    text = re.sub(r"</?head[^>]*>", "", text, flags=re.I)
    text = re.sub(r"<body[^>]*>", "", text, flags=re.I)
    text = re.sub(r"</body\s*>", "", text, flags=re.I)
    text = re.sub(r'<meta\s+charset[^>]*>', "", text, flags=re.I)
    text = re.sub(r'<meta\s+name="viewport"[^>]*>', "", text, flags=re.I)
    return text.strip()


def nav_banner() -> str:
    return """
  <div id="share-note" style="font-family:system-ui,-apple-system,'Segoe UI',sans-serif;
      background:#0f172a;color:#cbd5e1;font-size:12.5px;line-height:1.5;
      padding:8px 16px;display:flex;gap:12px;align-items:center;justify-content:center;">
    <span>Shared read-only build &middot; every score, reason code and letter below is
      real output captured from the scoring engine; the model itself runs server-side.</span>
    <button onclick="document.getElementById('share-note').remove()"
      style="background:none;border:1px solid #334155;color:#94a3b8;border-radius:5px;
      padding:2px 8px;cursor:pointer;font-size:12px;">Dismiss</button>
  </div>
"""


def build_docs_page(openapi: dict) -> str:
    rows = []
    for path, ops in sorted(openapi.get("paths", {}).items()):
        for method, op in ops.items():
            rows.append(
                "<tr><td class=m><span class='v %s'>%s</span></td>"
                "<td class=p>%s</td><td>%s</td></tr>"
                % (method, method.upper(), path, op.get("summary") or op.get("description", "") or "")
            )
    return """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>API Reference &middot; Alt-Credit Engine</title>
<link rel="stylesheet" href="static/css/global.css">
<style>
 body{background:#f8fafc;font-family:system-ui,-apple-system,'Segoe UI',sans-serif;margin:0;}
 .wrap{max-width:960px;margin:0 auto;padding:32px 20px 64px;}
 h1{font-size:24px;margin:0 0 6px;color:#0f172a;}
 p.sub{color:#64748b;font-size:14px;margin:0 0 24px;}
 table{width:100%%;border-collapse:collapse;background:#fff;border:1px solid #e2e8f0;border-radius:10px;overflow:hidden;}
 td{padding:9px 14px;border-bottom:1px solid #f1f5f9;font-size:13.5px;vertical-align:top;}
 td.m{width:84px;}td.p{font-family:ui-monospace,monospace;color:#0f172a;width:290px;}
 .v{font-size:11px;font-weight:700;padding:2px 7px;border-radius:4px;color:#fff;display:inline-block;}
 .v.get{background:#2563eb;}.v.post{background:#16a34a;}.v.patch{background:#d97706;}
 .v.delete{background:#dc2626;}
 a{color:#2563eb;}
</style></head>
<body>%s
<div class="wrap">
  <h1>API Reference</h1>
  <p class="sub">The interactive OpenAPI explorer is part of the running FastAPI service.
    This page lists the same contract for the shared build.
    <a href="fx/openapi.json">Raw OpenAPI schema</a> &middot; <a href="index.html">Back to the app</a></p>
  <table>%s</table>
</div></body></html>
""" % (nav_banner(), "\n".join(rows))


def build_compliance_page(data: dict) -> str:
    frameworks = "".join("<li>%s</li>" % f for f in data.get("frameworks", []))
    rights = "".join(
        "<tr><td class=k>%s</td><td>%s</td></tr>" % (k.replace("_", " "), v)
        for k, v in (data.get("borrower_rights") or {}).items()
    )
    return """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Compliance Summary &middot; Alt-Credit Engine</title>
<style>
 body{background:#f8fafc;font-family:system-ui,-apple-system,'Segoe UI',sans-serif;margin:0;color:#0f172a;}
 .wrap{max-width:860px;margin:0 auto;padding:32px 20px 64px;}
 h1{font-size:24px;margin:0 0 6px;}h2{font-size:16px;margin:28px 0 10px;}
 p.sub{color:#64748b;font-size:14px;margin:0 0 10px;}
 ul{padding-left:20px;font-size:14px;line-height:1.7;}
 table{width:100%%;border-collapse:collapse;background:#fff;border:1px solid #e2e8f0;border-radius:10px;overflow:hidden;}
 td{padding:9px 14px;border-bottom:1px solid #f1f5f9;font-size:13.5px;}
 td.k{width:210px;color:#64748b;text-transform:capitalize;}
 .card{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:14px 18px;font-size:13.5px;line-height:1.6;}
 a{color:#2563eb;}
</style></head>
<body>%s
<div class="wrap">
  <h1>Compliance Summary</h1>
  <p class="sub">Served live at <code>/consent/compliance</code>.
    <a href="index.html">Back to the app</a> &middot; <a href="fx/consent_compliance.json">Raw JSON</a></p>
  <h2>Frameworks</h2><ul>%s</ul>
  <h2>Borrower rights</h2><table>%s</table>
  <h2>Data handling</h2>
  <div class="card"><p><strong>Localization:</strong> %s</p><p><strong>Privacy:</strong> %s</p></div>
</div></body></html>
""" % (
        nav_banner(),
        frameworks,
        rights,
        data.get("data_localization", ""),
        data.get("privacy", ""),
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixtures", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    fx_src = Path(args.fixtures)
    out = Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    # 1. assets
    shutil.copytree(FRONTEND / "static", out / "static")
    shutil.copy(HERE / SHIM_TAG, out / "static" / SHIM_TAG)

    # 2. fixtures
    shutil.copytree(fx_src, out / "fx")

    # 3. share config consumed by the shim
    pending = json.loads((out / "fx" / "letters_pending.json").read_text())
    authorize_dir = out / "fx" / "authorize"
    any_auth = sorted(authorize_dir.glob("*.json"))
    auth_template = json.loads(any_auth[0].read_text()) if any_auth else {"scopes": []}
    all_scopes = auth_template.get("scopes", [])
    runs: dict[str, list[str]] = {}
    for f in sorted((out / "fx" / "assessment").glob("*.json")):
        lang, cohort = f.stem.split("_", 1)
        runs.setdefault(lang, []).append(cohort)
    demo_user = pending[0]["user_id"] if pending else None
    config = {
        "demo_user_id": demo_user,
        "pending_letter_users": [r["user_id"] for r in pending],
        "all_scopes": all_scopes,
        "authorize_template": auth_template,
        "assessment_runs": runs,
        "erasure_counts": {"vault": 5, "features": 1, "audit": 1},
    }
    (out / "fx" / "share_config.json").write_text(json.dumps(config, indent=1))

    # 4. pages
    route_map = {k: v for k, v in PAGE_ROUTES.items()}
    pages = 0
    for src in sorted(FRONTEND.glob("*.html")):
        text = rewrite(src.read_text())
        text = inject_shim(text, route_map, all_scopes)
        text = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + nav_banner(), text, count=1)
        if src.name == "index.html":
            text = strip_document_shell(text)
        (out / src.name).write_text(text)
        pages += 1

    # 5. FastAPI-only stand-ins
    openapi_path = out / "fx" / "openapi.json"
    if openapi_path.exists():
        (out / "docs.html").write_text(build_docs_page(json.loads(openapi_path.read_text())))
    compliance_path = out / "fx" / "consent_compliance.json"
    if compliance_path.exists():
        (out / "compliance.html").write_text(
            build_compliance_page(json.loads(compliance_path.read_text()))
        )

    fixtures = sum(1 for _ in (out / "fx").rglob("*.json"))
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"built {pages} pages + docs/compliance, {fixtures} fixtures, {size/1e6:.1f} MB -> {out}")


if __name__ == "__main__":
    main()
