import base64
import hashlib
import hmac
import html
import re
import secrets
import sqlite3
import time
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse

from gateway.auth import Actor, require_owner
from gateway.boc.approvable import Approvable
from gateway.boc.attempts import AttemptConflict
from gateway.boc.bank_page import bank_page
from gateway.boc.client import BocError
from gateway.fmt import eur

router = APIRouter()
BROWSER_COOKIE = "entoli_approval_session"
BROWSER_TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")
APPROVAL_LIFETIME_SECONDS = 600
BANK_APPROVAL_ERRORS = {
    "access_denied": "APPROVAL_CANCELLED",
    "badstate": "BANK_BAD_STATE",
}


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _browser_session(request: Request) -> str | None:
    value = request.cookies.get(BROWSER_COOKIE, "")
    return value if BROWSER_TOKEN.fullmatch(value) else None


def _bank_client(request: Request):
    client = request.app.state.boc_client
    if client is None:
        raise HTTPException(503, "BoC sandbox payment approval is not configured.")
    return client


def _hotel_approvable(request: Request, proposal_id: str, owner_id: str) -> Approvable | None:
    proposal = request.app.state.purchases.get_for_owner(proposal_id, owner_id)
    if proposal is None:
        return None
    if proposal.decision != "CLEAR":
        raise HTTPException(409, "This payment requires a clear proposal.")
    if (
        proposal.quote_expires_at is None or proposal.checked_recipient is None
        or proposal.amount_minor is None or proposal.currency is None
    ):
        raise HTTPException(409, "The checked payment details are unavailable.")
    expiry = min(proposal.quote_expires_at.timestamp(), time.time() + APPROVAL_LIFETIME_SECONDS)
    if expiry <= time.time():
        raise HTTPException(409, "The quote has expired. Get a new quote before paying.")
    return Approvable(
        owner_id=owner_id, purchase_id=proposal.purchase_id, quote_id=proposal.quote_id,
        bank_id=proposal.checked_recipient.bank_id, account_id=proposal.checked_recipient.account_id,
        amount_minor=proposal.amount_minor, currency=proposal.currency, expires_at=expiry,
    )


@router.post("/v1/payments/{proposal_id}/start-approval")
def start_approval(
    proposal_id: str, request: Request, response: Response,
    actor: Annotated[Actor, Depends(require_owner)],
) -> dict:
    return _begin_bank_approval(request, response, proposal_id, actor.owner_id)


def _begin_bank_approval(request: Request, response: Response, proposal_id: str, owner_id: str) -> dict:
    """Recheck, reserve the payment, start it at the bank, bind this browser to it. Shared by the button and the link."""
    # Hotel proposals (legacy) and invoice payments share the same bank flow below.
    approvable = _hotel_approvable(request, proposal_id, owner_id)
    if approvable is None:
        approvable = request.app.state.invoice_guard.approvable(proposal_id, owner_id)
    if approvable is None:
        raise HTTPException(404, "Payment proposal not found.")
    expiry = approvable.expires_at

    bank = _bank_client(request)
    attempts = request.app.state.attempts
    browser = _browser_session(request) or secrets.token_urlsafe(32)
    browser_hash = _digest(browser)
    state = hmac.new(browser.encode(), proposal_id.encode(), "sha256").hexdigest()
    payment = {
        "bank_id": approvable.bank_id,
        "account_id": approvable.account_id,
        "amount_minor": approvable.amount_minor,
        "currency": approvable.currency,
        "reference": f"ENTOLI-{_digest(proposal_id)[:16]}",
    }
    try:
        # A person who closed the bank window can start again: that takes over the unfinished attempt.
        restarted = attempts.restart(
            proposal_id=proposal_id, browser_hash=browser_hash, state_hash=_digest(state), expires_at=expiry)
        existing = None if restarted else attempts.reserve(
            proposal_id=proposal_id, owner_id=owner_id, purchase_id=approvable.purchase_id,
            quote_id=approvable.quote_id, browser_hash=browser_hash, state_hash=_digest(state),
            expires_at=expiry, has_conflict=approvable.has_conflict, **payment,
        )
    except AttemptConflict:
        raise HTTPException(409, "This purchase already has a payment attempt.") from None
    if existing:
        if (
            existing.payment_status == "AWAITING_BANK_APPROVAL"
            and existing.browser_hash == browser_hash
            and existing.bank_payment_id
        ):
            return {
                "payment_status": "AWAITING_BANK_APPROVAL",
                "approval_url": bank.approval_url(payment_id=existing.bank_payment_id, state=state),
            }
        raise HTTPException(409, "A payment attempt already exists. Check its current status.")

    try:
        started = bank.start_payment(state=state, **payment)
        attempts.awaiting_approval(proposal_id, started.payment_id)
    except BocError as error:
        attempts.finish(
            proposal_id, previous_status="INITIATING",
            status="NEEDS_RECONCILIATION" if error.uncertain else "FAILED",
        )
        raise HTTPException(502, "BoC could not confirm payment initiation. Check the payment status.") from None
    except sqlite3.IntegrityError:
        attempts.finish(proposal_id, previous_status="INITIATING", status="NEEDS_RECONCILIATION")
        raise HTTPException(502, "The bank payment reference requires review.") from None

    response.set_cookie(
        BROWSER_COOKIE, browser, httponly=True, secure=request.url.scheme == "https",
        samesite="lax", path="/v1",
    )
    return {"payment_status": "AWAITING_BANK_APPROVAL", "approval_url": started.approval_url}


STATIC = Path(__file__).resolve().parent.parent / "web" / "static"


def _inline(name: str) -> str:
    try:
        return "data:image/png;base64," + base64.b64encode((STATIC / name).read_bytes()).decode()
    except OSError:
        return ""


PAGE_CSS = """
:root{color-scheme:light dark;--bg:#f5f7fc;--card:#fff;--ink:#0c1424;--ink2:#414d62;--ink3:#626e83;--line:rgba(12,20,36,.10);--raised:#f0f3fb;--brand:#2b4eff;--ok:#254596;--ok-bg:#e8edfc;--warn:#a86411;--warn-bg:#fbefd9;--bad:#b23a2a;--bad-bg:#fbe7e2}
@media (prefers-color-scheme:dark){:root{--bg:#161719;--card:#1f2023;--ink:#ececec;--ink2:#b8bcc6;--ink3:#8e95a3;--line:rgba(255,255,255,.10);--raised:#2a2c30;--brand:#6f89ff;--ok:#9db4ff;--ok-bg:rgba(80,120,255,.18);--warn:#f0b060;--warn-bg:rgba(201,121,26,.22);--bad:#ff8d7b;--bad-bg:rgba(178,58,42,.25)}}
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;padding:24px 16px;background:var(--bg);color:var(--ink);font:500 16px/1.5 Manrope,system-ui,-apple-system,"Segoe UI",sans-serif;-webkit-font-smoothing:antialiased}
main{width:min(440px,100%);background:var(--card);border:1px solid var(--line);border-radius:24px;padding:28px 28px 24px;box-shadow:0 1px 2px rgba(12,20,36,.06),0 24px 60px -28px rgba(12,20,36,.45);text-align:center;animation:rise .45s cubic-bezier(.22,1,.36,1) both}
@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
.logo{height:29px;display:block;margin:0 auto 26px}.logo.dark{display:none}@media (prefers-color-scheme:dark){.logo.dark{display:block}.logo.light{display:none}}
.badge{width:76px;height:76px;margin:0 auto 18px;border-radius:50%;display:grid;place-items:center;background:var(--ok-bg);color:var(--ok)}
.badge.problem{background:var(--warn-bg);color:var(--warn)}.badge.bad{background:var(--bad-bg);color:var(--bad)}
.badge svg{width:38px;height:38px;fill:none;stroke:currentColor;stroke-width:3.2;stroke-linecap:round;stroke-linejoin:round}
.badge .tick{stroke-dasharray:34;stroke-dashoffset:34;animation:draw .6s .25s cubic-bezier(.22,1,.36,1) forwards}@keyframes draw{to{stroke-dashoffset:0}}
.spin{width:34px;height:34px;border-radius:50%;border:3.5px solid currentColor;border-right-color:transparent;animation:turn .9s linear infinite}@keyframes turn{to{transform:rotate(360deg)}}
h1{margin:0 0 6px;font-size:26px;line-height:1.2;font-weight:800;letter-spacing:-.02em}
.lede{margin:0 0 4px;color:var(--ink2);font-size:15.5px}.amount{font-size:34px;font-weight:800;letter-spacing:-.02em;margin:10px 0 0;font-variant-numeric:tabular-nums}
.to{margin:2px 0 0;color:var(--ink2);font-size:14.5px}
.receipt{margin:22px 0 0;padding:14px 16px;border-radius:16px;background:var(--raised);text-align:left}
.receipt small{display:flex;align-items:center;justify-content:space-between;gap:10px;color:var(--ink3);font-weight:700;font-size:12.5px}
.receipt small img{height:18px;width:auto;border-radius:3px;background:#fff;padding:2px 6px}
.ref{display:flex;align-items:center;gap:10px;margin-top:8px}.ref code{flex:1;font:500 13px/1.4 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;overflow-wrap:anywhere}
button{font:inherit;font-weight:700;font-size:13.5px;height:34px;padding:0 14px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer}
button:hover{border-color:var(--ink3)}button.primary{height:46px;width:100%;margin-top:20px;font-size:15px;background:var(--brand);border-color:var(--brand);color:#fff}
.after{margin:16px 0 0;color:var(--ink3);font-size:13.5px}
@media (prefers-reduced-motion:reduce){*{animation:none!important}.badge .tick{stroke-dashoffset:0}}
"""

PAGE_ICON = {
    "ok": '<svg viewBox="0 0 24 24" aria-hidden="true"><path class="tick" d="M5 12.5l4.2 4.2L19 7"/></svg>',
    "problem": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 7v6.5M12 17.2v.1"/></svg>',
    "bad": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 7l10 10M17 7L7 17"/></svg>',
    "wait": '<div class="spin" aria-hidden="true"></div>',
}
VIA_LINK_COOKIE = "entoli_via_link"


def _page(title: str, body: str, status: int = 200, refresh: bool = False, *, kind: str = "problem",
          headline: str | None = None, to: str | None = None, reference: str | None = None,
          closing: str | None = None) -> HTMLResponse:
    """The page the owner lands on from the AI's link: one calm screen that says what happened."""
    esc = html.escape
    ink, light = _inline("entoli-wordmark-ink.png"), _inline("entoli-wordmark-light.png")
    bank = _inline("boc-logo.png")
    logo = (f'<img class="logo light" src="{ink}" alt="Entoli"><img class="logo dark" src="{light}" alt="">' if ink else "")
    receipt = ""
    if reference:
        receipt = (
            f'<div class="receipt"><small><span>Bank reference</span>'
            f'{f"""<img src="{bank}" alt="Bank of Cyprus">""" if bank else ""}</small>'
            f'<div class="ref"><code id="ref">{esc(reference)}</code>'
            '<button type="button" id="copy">Copy</button></div></div>'
        )
    script = (
        "<script>copy.onclick=()=>navigator.clipboard.writeText(ref.textContent).then(()=>{copy.textContent='Copied';"
        "setTimeout(()=>copy.textContent='Copy',1600)});"
        "done.onclick=()=>{window.close();done.textContent='You can close this tab now'}</script>"
        if reference else "<script>done.onclick=()=>{window.close();done.textContent='You can close this tab now'}</script>"
    )
    page = (
        "<!doctype html><html lang=en><meta charset=utf-8>"
        "<meta name=viewport content='width=device-width,initial-scale=1'><title>Entoli</title>"
        + ("<meta http-equiv=refresh content=2>" if refresh else "")
        + "<link rel=preconnect href=https://fonts.googleapis.com>"
        "<link rel=stylesheet href='https://fonts.googleapis.com/css2?family=Manrope:wght@500;700;800&display=swap'>"
        f"<style>{PAGE_CSS}</style><body><main>{logo}"
        f'<div class="badge {"" if kind == "ok" or kind == "wait" else kind}">{PAGE_ICON["ok" if kind == "ok" else kind]}</div>'
        f"<h1>{esc(headline or title)}</h1><p class=lede>{esc(body)}</p>"
        + (f'<p class="to">{esc(to)}</p>' if to else "")
        + receipt
        + ("" if refresh else '<button class="primary" type="button" id="done">Close this tab</button>')
        + (f'<p class="after">{esc(closing)}</p>' if closing else "")
        + "</main>" + ("" if refresh else script)
    )
    return HTMLResponse(page, status_code=status)


@router.get("/approve/{token}", include_in_schema=False)
def approve_with_link(token: str, request: Request):
    """Open the one-time link the AI gave you: it takes you to the bank. Whoever opens it still needs your bank login."""
    claimed = request.app.state.invoice_guard.consume_approval_link(token)
    if claimed is None:
        return _page("This link no longer works",
                     "It was already used or has expired. Ask your AI for a new one.", 410)
    owner_id, proposal_id, releases_hold = claimed
    redirect = RedirectResponse("/", status_code=303)
    try:
        if releases_hold:
            request.app.state.invoice_guard.release_hold(owner_id, proposal_id)
        started = _begin_bank_approval(request, redirect, proposal_id, owner_id)
    except HTTPException as error:
        return _page("This payment cannot be started", str(error.detail), error.status_code)
    redirect.headers["location"] = started["approval_url"]
    redirect.set_cookie(VIA_LINK_COOKIE, "1", httponly=True, samesite="lax", path="/v1", max_age=1800,
                        secure=request.url.scheme == "https")
    return redirect


@router.get("/v1/bank/done/{proposal_id}", include_in_schema=False)
def bank_done(proposal_id: str, request: Request):
    """A plain page to land on after the bank, for people who started from the AI's link."""
    browser = _browser_session(request)
    result = request.app.state.attempts.browser_result(proposal_id, _digest(browser)) if browser else None
    if result is None:
        return _page("Not found", "This payment result is not available to this browser.", 404)
    status = result["payment_status"]
    if status == "COMPLETED":
        return bank_page("ok", "Payment completed", "Your payment has been sent.", status="Completed",
                         details=_paid_details(request, proposal_id, browser), reference=result.get("bank_reference"),
                         closing="Back in your AI chat, the payment card updates by itself.")
    if status in ("INITIATING", "AWAITING_BANK_APPROVAL", "EXECUTING"):
        return bank_page("wait", "Processing your payment", "Please wait. This page refreshes by itself.",
                         status="Processing", refresh=True)
    if status == "NEEDS_RECONCILIATION":
        return bank_page("problem", "We could not confirm the payment", "Do not pay again until it has been checked.",
                         status="Needs checking", closing="Tell the team. They will check it with the bank.")
    return bank_page("bad", "Payment not completed", "The payment did not go through, and nothing was paid.",
                     status="Not paid", closing="You can ask your AI for a new approval link.")


def _paid_details(request: Request, proposal_id: str, browser: str) -> list[tuple[str, str, str]]:
    """Amount, payee and invoice of an invoice payment, as page rows. A purchase proposal has none of these here."""
    attempt = request.app.state.attempts.browser_attempt(proposal_id, _digest(browser))
    view = attempt and request.app.state.invoice_guard.get_for_actor(attempt.owner_id, proposal_id, None)
    review = view and view.get("review")
    if not review:
        return []
    return [("Amount", f"\u20ac{review['amount_minor'] / 100:,.2f}", "amount"),
            ("Paid to", review["supplier_name"], ""), ("Invoice", review["invoice_no"], "")]


@router.get("/v1/bank/callback", include_in_schema=False)
def bank_callback(request: Request):
    params = request.query_params
    states, codes, errors = (params.getlist(key) for key in ("state", "code", "error"))
    browser = _browser_session(request)
    if (
        browser is None or len(states) != 1 or not re.fullmatch(r"[0-9a-f]{64}", states[0])
        or not (
            (len(codes) == 1 and not errors and 0 < len(codes[0].strip()) <= 2048)
            or (len(errors) == 1 and not codes and errors[0] in BANK_APPROVAL_ERRORS)
        )
    ):
        raise HTTPException(400, "The bank approval return could not be validated.")

    bank = _bank_client(request)
    attempts = request.app.state.attempts
    attempt, claimed = attempts.claim_callback(
        state_hash=_digest(states[0]), browser_hash=_digest(browser),
        failure_code=BANK_APPROVAL_ERRORS[errors[0]] if errors else None,
    )
    if attempt is None:
        raise HTTPException(400, "The bank approval return could not be validated.")
    if claimed:
        try:
            completed = bank.complete_payment(payment_id=attempt.bank_payment_id, code=codes[0])
        except BocError as error:
            attempts.finish(
                attempt.proposal_id, previous_status="EXECUTING",
                status="NEEDS_RECONCILIATION" if error.uncertain else "FAILED",
            )
        else:
            if completed.code == "CPLT" and completed.bank_reference:
                attempts.finish(
                    attempt.proposal_id, previous_status="EXECUTING", status="COMPLETED",
                    bank_reference=completed.bank_reference, result_code="CPLT",
                )
            else:
                attempts.finish(
                    attempt.proposal_id, previous_status="EXECUTING", status="NEEDS_RECONCILIATION",
                )
    if claimed or attempt.payment_status == "AWAITING_BANK_APPROVAL":
        request.app.state.invoice_guard.on_payment_result(attempt.owner_id, attempt.proposal_id)
    return RedirectResponse(
        f"/v1/payments/{attempt.proposal_id}/bank-result", status_code=303,
    )


@router.get("/v1/payments/{proposal_id}/bank-result", include_in_schema=False)
def bank_result(proposal_id: str, request: Request):
    browser = _browser_session(request)
    if browser:
        result = request.app.state.attempts.browser_result(proposal_id, _digest(browser))
        if result:
            if "text/html" in request.headers.get("accept", ""):
                if request.cookies.get(VIA_LINK_COOKIE):
                    return RedirectResponse(f"/v1/bank/done/{proposal_id}", status_code=303)
                if request.app.state.web_enabled:
                    return RedirectResponse(f"/app/#/home?paid={proposal_id}", status_code=303)
            return result
    raise HTTPException(404, "Payment result not found for this browser session.")
