from dataclasses import dataclass
from hmac import compare_digest
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

DEMO_OWNER_ID = "demo-owner"
DEMO_AGENT_ID = "demo-agent"

bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class Actor:
    owner_id: str
    agent_id: str | None = None


def require_actor(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Actor:
    if credentials:
        provided = credentials.credentials.encode()
        for token, actor in request.app.state.actor_tokens:
            if compare_digest(provided, token):
                return actor
        identity = getattr(request.app.state, "identity", None)
        actor = identity.resolve(credentials.credentials) if identity else None
        if actor:
            return actor
    raise HTTPException(401, "Valid credentials are required.", headers={"WWW-Authenticate": "Bearer"})


def require_agent(actor: Annotated[Actor, Depends(require_actor)]) -> Actor:
    if actor.agent_id is None:
        raise HTTPException(403, "A scoped agent credential is required.")
    return actor


def require_owner(actor: Annotated[Actor, Depends(require_actor)]) -> Actor:
    if actor.agent_id is not None:
        raise HTTPException(403, "Only the customer can start bank approval.")
    return actor
