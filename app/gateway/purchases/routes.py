from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response

from gateway.auth import Actor, require_actor, require_agent

from .models import ProposalRequest, StoredProposal
from .repository import IdempotencyConflict, IntentNotFound

router = APIRouter(prefix="/v1/payments", tags=["payment proposals"])


def review_response(request: Request, proposal: StoredProposal) -> dict[str, object]:
    review = proposal.public_response()
    status = request.app.state.attempts.status_for(proposal.proposal_id)
    if status:
        review["payment_status"] = status["payment_status"]
        for field in ("bank_reference", "failure_code"):
            if status.get(field):
                review[field] = status[field]
    return review


@router.post("", status_code=201)
def create_proposal(
    body: ProposalRequest,
    request: Request,
    response: Response,
    actor: Annotated[Actor, Depends(require_agent)],
    idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=200)],
) -> dict[str, object]:
    if actor.agent_id is None:
        raise HTTPException(403, detail="An agent credential is required.")
    try:
        proposal, created = request.app.state.purchases.create(
            actor.owner_id, actor.agent_id, idempotency_key, body
        )
    except IdempotencyConflict as exc:
        raise HTTPException(409, detail="The idempotency key already identifies a different proposal.") from exc
    except IntentNotFound as exc:
        raise HTTPException(404, detail="Confirmed purchase intent not found.") from exc
    if not created:
        response.status_code = 200
    return review_response(request, proposal)


@router.get("/{proposal_id}")
def get_proposal(
    proposal_id: str,
    request: Request,
    actor: Annotated[Actor, Depends(require_actor)],
) -> dict[str, object]:
    proposal = request.app.state.purchases.get_for_actor(proposal_id, actor.owner_id, actor.agent_id)
    if proposal is None:
        raise HTTPException(404, detail="Payment proposal not found.")
    return review_response(request, proposal)
