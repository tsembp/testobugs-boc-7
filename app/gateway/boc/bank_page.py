"""The page the owner lands on after the bank, dressed as a Bank of Cyprus confirmation page.

It is a hackathon demo page and says so in its footer. The colours are the bank's own: teal and yellow on white.
"""

import base64
import html
from pathlib import Path

from fastapi.responses import HTMLResponse

STATIC = Path(__file__).resolve().parent.parent / "web" / "static"

CSS = """
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:flex;flex-direction:column;background:#fff;color:#1c2b33;font:16px/1.55 "Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
header{border-bottom:1px solid #e3e9ec;box-shadow:0 2px 8px rgba(0,50,70,.06)}
.bar{max-width:1100px;margin:0 auto;padding:12px 20px;display:flex;align-items:center;justify-content:space-between}
.bar img{height:46px;width:auto;display:block}
.secure{display:inline-flex;align-items:center;gap:10px;color:#005a73;font-size:14px;font-weight:600}
.secure i{display:grid;place-items:center;width:36px;height:36px;border-radius:6px;background:#fdb728}
.secure svg{width:18px;height:18px;fill:none;stroke:#005a73;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
main{flex:1;width:100%;max-width:640px;margin:0 auto;padding:40px 20px 28px;animation:rise .4s ease both}
@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
.crumb{margin:0 0 8px;color:#5a6b73;font-size:13.5px}
h1{margin:0 0 6px;color:#005a73;font-size:32px;line-height:1.2;font-weight:600}
h1::after{content:"";display:block;width:64px;height:3px;margin-top:12px;background:#fdb728}
.lede{margin:16px 0 22px;color:#3d4f58;font-size:17px}
.panel{border:1px solid #d5dfe3;border-radius:4px;background:#fff}
.panel-head{display:flex;align-items:center;gap:14px;padding:18px 22px;border-bottom:1px solid #e3e9ec;background:#f4f8f9}
.badge{flex:none;width:44px;height:44px;border-radius:50%;display:grid;place-items:center;background:#005a73;color:#fff}
.badge.problem{background:#fdb728;color:#005a73}.badge.bad{background:#b3261e}
.badge svg{width:24px;height:24px;fill:none;stroke:currentColor;stroke-width:3;stroke-linecap:round;stroke-linejoin:round}
.badge .tick{stroke-dasharray:30;stroke-dashoffset:30;animation:draw .5s .2s ease forwards}@keyframes draw{to{stroke-dashoffset:0}}
.spin{width:22px;height:22px;border-radius:50%;border:3px solid #fff;border-right-color:transparent;animation:turn .9s linear infinite}@keyframes turn{to{transform:rotate(360deg)}}
.status{font-size:18px;font-weight:600;color:#005a73}
dl{margin:0;padding:6px 22px 10px}dl div{display:flex;gap:16px;justify-content:space-between;align-items:baseline;padding:12px 0;border-bottom:1px solid #eef2f4}
dl div:last-child{border-bottom:0}dt{color:#5a6b73;font-size:14.5px}dd{margin:0;text-align:right;font-weight:600;overflow-wrap:anywhere}
dd.amount{font-size:22px;color:#005a73}dd code{font:500 13px/1.4 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
.copy{margin-left:10px;padding:3px 12px;border:1px solid #005a73;border-radius:4px;background:#fff;color:#005a73;font:600 13px inherit;cursor:pointer}
.copy:hover{background:#005a73;color:#fff}
.actions{margin-top:24px}
.btn{padding:12px 28px;border:2px solid #fdb728;border-radius:4px;background:#fdb728;color:#00323f;font:700 16px inherit;cursor:pointer}
.btn:hover{background:#f5a800;border-color:#f5a800}
.after{margin:14px 0 0;color:#5a6b73;font-size:14px}
.powered{display:flex;align-items:center;justify-content:center;gap:10px;margin:34px 0 0;color:#5a6b73;font-size:13.5px}
.powered img{height:24px;width:auto;display:block}
footer{background:#005a73;color:#d8e8ee;font-size:13.5px}
footer .bar{display:block;padding:22px 20px}footer p{margin:0}
.legal{background:#fff;border-top:4px solid #fdb728;color:#5a6b73;font-size:13px}
.legal .bar{padding:16px 20px;gap:16px;flex-wrap:wrap}.legal img{height:34px}
@media (prefers-reduced-motion:reduce){*{animation:none!important}.badge .tick{stroke-dashoffset:0}}
@media (max-width:520px){h1{font-size:27px}dl div{flex-direction:column;gap:2px}dd{text-align:left}}
"""

ICON = {
    "ok": '<svg viewBox="0 0 24 24" aria-hidden="true"><path class="tick" d="M5 12.5l4.2 4.2L19 7"/></svg>',
    "problem": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 6.5v7M12 17.4v.1"/></svg>',
    "bad": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 7l10 10M17 7L7 17"/></svg>',
    "wait": '<div class="spin" aria-hidden="true"></div>',
}
LOCK = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>'


def _inline(name: str) -> str:
    try:
        return "data:image/png;base64," + base64.b64encode((STATIC / name).read_bytes()).decode()
    except OSError:
        return ""


def bank_page(kind: str, headline: str, lede: str, *, status: str, details: list[tuple[str, str, str]] | None = None,
              reference: str | None = None, closing: str | None = None, refresh: bool = False) -> HTMLResponse:
    """`kind` is ok, wait, problem or bad. `details` are (label, value, css class) rows."""
    esc = html.escape
    boc, wordmark = _inline("boc-logo.png"), _inline("entoli-wordmark-ink.png")
    rows = "".join(f'<div><dt>{esc(label)}</dt><dd class="{css}">{esc(value)}</dd></div>' for label, value, css in details or [])
    if reference:
        rows += (f'<div><dt>Bank reference</dt><dd><code id="ref">{esc(reference)}</code>'
                 '<button class="copy" type="button" id="copy">Copy</button></dd></div>')
    script = ("<script>const c=document.getElementById('copy');if(c)c.onclick=()=>navigator.clipboard.writeText("
              "document.getElementById('ref').textContent).then(()=>{c.textContent='Copied';"
              "setTimeout(()=>c.textContent='Copy',1600)});"
              "document.getElementById('done').onclick=e=>{window.close();e.target.textContent='You can close this tab now'}"
              "</script>")
    badge_class = "" if kind in ("ok", "wait") else kind
    page = (
        "<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
        "<title>Bank of Cyprus · Payment</title>" + ("<meta http-equiv=refresh content=2>" if refresh else "")
        + f"<style>{CSS}</style><header><div class=bar>"
        f'<img src="{boc}" alt="Bank of Cyprus"><span class=secure>Secure payment<i>{LOCK}</i></span></div></header>'
        f"<main><p class=crumb>Payments &rsaquo; Confirmation</p><h1>{esc(headline)}</h1><p class=lede>{esc(lede)}</p>"
        f'<section class=panel><div class=panel-head><span class="badge {badge_class}">{ICON[kind]}</span>'
        f"<span class=status>{esc(status)}</span></div>" + (f"<dl>{rows}</dl>" if rows else "") + "</section>"
        + ("" if refresh else '<div class=actions><button class=btn type=button id=done>Close this tab</button></div>')
        + (f"<p class=after>{esc(closing)}</p>" if closing else "")
        + f'<p class=powered>Powered by <img src="{wordmark}" alt="Entoli"></p></main>'
        "<footer><div class=bar><p>Hackathon demo page for the Bank of Cyprus Fintech Hackathon. The payment was made "
        "in the Bank of Cyprus sandbox, with no real money.</p></div></footer>"
        f'<div class=legal><div class=bar><img src="{boc}" alt="Bank of Cyprus"><span>&copy; 2026 Bank of Cyprus Group</span></div></div>'
        + ("" if refresh else script)
    )
    return HTMLResponse(page)
