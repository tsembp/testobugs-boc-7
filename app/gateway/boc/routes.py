import hashlib
import hmac
import re
import secrets
import sqlite3
import time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse

from gateway.auth import Actor, require_owner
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


@router.post("/v1/payments/{proposal_id}/start-approval")
def start_approval(
    proposal_id: str, request: Request, response: Response,
    actor: Annotated[Actor, Depends(require_owner)],
) -> dict:
    proposal = request.app.state.purchases.get_for_owner(proposal_id, actor.owner_id)
    if proposal is None:
        raise HTTPException(404, "Payment proposal not found.")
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

    bank = _bank_client(request)
    attempts = request.app.state.attempts
    browser = _browser_session(request) or secrets.token_urlsafe(32)
    browser_hash = _digest(browser)
    state = hmac.new(browser.encode(), proposal_id.encode(), "sha256").hexdigest()
    recipient = proposal.checked_recipient
    payment = {
        "bank_id": recipient.bank_id,
        "account_id": recipient.account_id,
        "amount_minor": proposal.amount_minor,
        "currency": proposal.currency,
        "reference": f"ENTOLI-{_digest(proposal_id)[:16]}",
    }
    try:
        existing = attempts.reserve(
            proposal_id=proposal_id, owner_id=actor.owner_id, purchase_id=proposal.purchase_id,
            quote_id=proposal.quote_id, browser_hash=browser_hash, state_hash=_digest(state),
            expires_at=expiry, **payment,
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
    return RedirectResponse(
        f"/v1/payments/{attempt.proposal_id}/bank-result", status_code=303,
    )


@router.get("/v1/payments/{proposal_id}/bank-result", include_in_schema=False)
def bank_result(proposal_id: str, request: Request) -> dict:
    browser = _browser_session(request)
    if browser:
        result = request.app.state.attempts.browser_result(proposal_id, _digest(browser))
        if result:
            return result
    raise HTTPException(404, "Payment result not found for this browser session.")
