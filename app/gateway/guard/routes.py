from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StrictInt

from gateway.auth import Actor, require_actor, require_agent, require_owner
from gateway.guard.payments import IdempotencyConflict, InvoiceGuard, InvoiceNotFound
from gateway.purchases.routes import get_proposal as get_hotel_proposal

router = APIRouter(tags=["invoice payments"])


class InvoicePaymentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    invoice_id: str = Field(min_length=1, max_length=40)
    recipient_account_id: str = Field(min_length=1, max_length=80)
    amount_minor: StrictInt = Field(ge=-(2**63), lt=2**63)


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["approve", "reject"]


def _guard(request: Request) -> InvoiceGuard:
    return request.app.state.invoice_guard


@router.post("/v1/invoice-payments", status_code=201)
def propose_invoice_payment(
    body: InvoicePaymentRequest, request: Request, response: Response,
    actor: Annotated[Actor, Depends(require_agent)],
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=200)],
) -> dict:
    try:
        view, created = _guard(request).propose(
            actor.owner_id, actor.agent_id, idempotency_key, invoice_id=body.invoice_id,
            recipient_account_id=body.recipient_account_id, amount_minor=body.amount_minor,
        )
    except IdempotencyConflict:
        raise HTTPException(409, "The idempotency key already identifies a different proposal.") from None
    except InvoiceNotFound:
        raise HTTPException(404, "Invoice not found.") from None
    if not created:
        response.status_code = 200
    return view


@router.get("/v1/payments")
def list_payments(request: Request, actor: Annotated[Actor, Depends(require_actor)]) -> dict:
    return _guard(request).list_for(actor.owner_id, actor.agent_id)


@router.get("/v1/payments/{proposal_id}")
def get_payment(proposal_id: str, request: Request, actor: Annotated[Actor, Depends(require_actor)]) -> dict:
    """Invoice payments first, then the legacy hotel proposals."""
    found = _guard(request).get_for_actor(actor.owner_id, proposal_id, actor.agent_id, whole_owner=True)
    return found if found is not None else get_hotel_proposal(proposal_id, request, actor)


@router.post("/v1/payments/{proposal_id}/decision")
def decide(proposal_id: str, body: Decision, request: Request, actor: Annotated[Actor, Depends(require_owner)]) -> dict:
    return _guard(request).decide(actor.owner_id, proposal_id, body.action)


@router.post("/v1/payments/{proposal_id}/approval-link")
def approval_link(proposal_id: str, request: Request, actor: Annotated[Actor, Depends(require_agent)]) -> dict:
    """A one-time link the owner can open to go to the bank. The AI cannot use it: authorising needs the owner's bank login."""
    token = _guard(request).create_approval_link(actor.owner_id, actor.agent_id, proposal_id)
    return {"url": f"{request.app.state.owner_url}/approve/{token}",
            "expires_in_seconds": InvoiceGuard.LINK_LIFETIME_SECONDS}


@router.post("/v1/payments/{proposal_id}/cancel")
def cancel(proposal_id: str, request: Request, actor: Annotated[Actor, Depends(require_agent)]) -> dict:
    """The owner tapped Cancel on a card in their AI chat. Rejecting only lowers risk, so it needs no bank login:
    the same rejection as in the owner app, refused once the bank step has started."""
    _guard(request).decide(actor.owner_id, proposal_id, "reject", via="chat")
    return _guard(request).get_for_actor(actor.owner_id, proposal_id, actor.agent_id, whole_owner=True)


@router.post("/v1/payments/{proposal_id}/accept-account-change")
def accept_account_change(proposal_id: str, request: Request, actor: Annotated[Actor, Depends(require_owner)]) -> dict:
    return _guard(request).accept_account_change(actor.owner_id, proposal_id)


@router.post("/v1/payments/{proposal_id}/withdraw-report")
def withdraw_report(proposal_id: str, request: Request, actor: Annotated[Actor, Depends(require_owner)]) -> dict:
    return _guard(request).withdraw_report(actor.owner_id, proposal_id)


@router.post("/v1/payments/{proposal_id}/report-scam")
def report_scam(proposal_id: str, request: Request, actor: Annotated[Actor, Depends(require_owner)]) -> dict:
    return _guard(request).report_scam(actor.owner_id, proposal_id)
