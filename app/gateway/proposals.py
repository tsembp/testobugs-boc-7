"""One list of payment proposals per owner. What is in it depends on who the owner is: a business sees its invoice
proposals, an individual sees the purchases their AI proposed. The two are never mixed."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from gateway.auth import DEMO_OWNER_ID, Actor, require_actor
from gateway.purchases.routes import review_response

router = APIRouter(tags=["proposals"])


def owner_kind(owner_id: str) -> str:
    # Until owners carry a type of their own, the individual demo is the one built-in owner.
    return "individual" if owner_id == DEMO_OWNER_ID else "business"


@router.get("/v1/proposals")
def list_proposals(request: Request, actor: Annotated[Actor, Depends(require_actor)]) -> dict:
    kind = owner_kind(actor.owner_id)
    if kind == "individual":
        proposals = request.app.state.purchases.list_for_actor(actor.owner_id, None)
        return {"kind": kind, "payments": [review_response(request, p) for p in proposals]}
    return {"kind": kind, **request.app.state.invoice_guard.list_for(actor.owner_id, actor.agent_id, whole_owner=True)}
