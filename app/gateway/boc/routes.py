import hashlib
import hmac
import html
import re
import secrets
import sqlite3
import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse

from gateway.auth import Actor, require_owner
from gateway.boc.approvable import Approvable
from gateway.boc.attempts import AttemptConflict
from gateway.boc.client import BocError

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
        existing = attempts.reserve(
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


PAGE = (
    "<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
    "<title>Entoli</title>{refresh}<body style=\"font:16px/1.5 system-ui,sans-serif;max-width:32rem;margin:15vh auto;"
    "padding:0 1rem;color:#171717\"><h1 style='font-weight:500;font-size:1.5rem'>{title}</h1><p>{body}</p>"
)
VIA_LINK_COOKIE = "entoli_via_link"


def _page(title: str, body: str, status: int = 200, refresh: bool = False) -> HTMLResponse:
    meta = "<meta http-equiv=refresh content=2>" if refresh else ""
    return HTMLResponse(PAGE.format(title=html.escape(title), body=html.escape(body), refresh=meta), status_code=status)


@router.get("/approve/{token}", include_in_schema=False)
def approve_with_link(token: str, request: Request):
    """Open the one-time link the AI gave you: it takes you to the bank. Whoever opens it still needs your bank login."""
    claimed = request.app.state.invoice_guard.consume_approval_link(token)
    if claimed is None:
        return _page("This link no longer works",
                     "It was already used or has expired. Ask your AI for a new one.", 410)
    owner_id, proposal_id = claimed
    redirect = RedirectResponse("/", status_code=303)
    try:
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
        return _page("Payment completed", f"Bank reference {result.get('bank_reference', '')}. "
                     "You can close this tab and ask Claude whether it went through.")
    if status in ("INITIATING", "AWAITING_BANK_APPROVAL", "EXECUTING"):
        return _page("Waiting for the bank", "This page refreshes by itself.", refresh=True)
    if status == "NEEDS_RECONCILIATION":
        return _page("The bank did not confirm the payment",
                     "Do not pay again until it has been checked.")
    return _page("Not paid", "The payment did not go through, and nothing was paid.")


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
