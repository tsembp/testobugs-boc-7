"""Businesses, AI agents and their credentials.

Owner tokens come from the environment (hackathon login). Agent tokens are created by the owner,
shown once and stored only as a SHA-256 hash. Every request looks the agent up, so revoking an
agent stops its token immediately.
"""

import hashlib
import secrets
from hmac import compare_digest
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from gateway.auth import Actor, require_owner
from gateway.db import now_iso, session


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class Identity:
    def __init__(self, db_path: Path | str, owner_tokens: dict[str, str] | None = None) -> None:
        self.db_path = db_path
        self.owner_tokens = {token.encode(): owner for token, owner in (owner_tokens or {}).items() if token}

    def add_owner_token(self, token: str, owner_id: str) -> None:
        self.owner_tokens[token.encode()] = owner_id

    def ensure_owner(self, owner_id: str, name: str) -> None:
        with session(self.db_path) as db:
            db.execute("INSERT OR IGNORE INTO owners (owner_id, name) VALUES (?, ?)", (owner_id, name))

    def owners(self) -> list[dict]:
        with session(self.db_path) as db:
            return [dict(row) for row in db.execute("SELECT owner_id, name FROM owners ORDER BY name")]

    def owner_exists(self, owner_id: str) -> bool:
        with session(self.db_path) as db:
            return db.execute("SELECT 1 FROM owners WHERE owner_id = ?", (owner_id,)).fetchone() is not None

    def resolve(self, token: str) -> Actor | None:
        provided = token.encode()
        for known, owner_id in self.owner_tokens.items():
            if compare_digest(provided, known):
                return Actor(owner_id)
        with session(self.db_path) as db:
            row = db.execute(
                "SELECT agent_id, owner_id FROM agents WHERE token_hash = ? AND active = 1", (_hash(token),)
            ).fetchone()
        return Actor(row["owner_id"], row["agent_id"]) if row else None

    def create_agent(self, owner_id: str, name: str, max_payment_minor: int | None) -> tuple[dict, str]:
        token = "eag_" + secrets.token_urlsafe(32)
        agent_id = "agent_" + uuid4().hex[:12]
        with session(self.db_path) as db:
            db.execute(
                "INSERT INTO agents (agent_id, owner_id, name, token_hash, active, max_payment_minor, created_at)"
                " VALUES (?, ?, ?, ?, 1, ?, ?)",
                (agent_id, owner_id, name, _hash(token), max_payment_minor, now_iso()),
            )
        return self.get_agent(owner_id, agent_id), token

    def provision_agent(self, owner_id: str, token: str, name: str = "Claude") -> None:
        """Register a connector token chosen by the operator (host settings), so its URL survives restarts.

        A switched-off connection stays off while the database lives; on a host whose disk is wiped on restart
        it comes back, so remove the token from the host settings to cancel it for good."""
        digest = _hash(token)
        with session(self.db_path) as db:
            db.execute(
                "INSERT OR IGNORE INTO agents (agent_id, owner_id, name, token_hash, active, max_payment_minor, created_at)"
                " VALUES (?, ?, ?, ?, 1, NULL, ?)",
                ("agent_p_" + digest[:10], owner_id, name, digest, now_iso()),
            )

    def get_agent(self, owner_id: str, agent_id: str) -> dict | None:
        with session(self.db_path) as db:
            row = db.execute(
                "SELECT agent_id, name, active, max_payment_minor, created_at FROM agents"
                " WHERE owner_id = ? AND agent_id = ?",
                (owner_id, agent_id),
            ).fetchone()
        return {**dict(row), "active": bool(row["active"])} if row else None

    def list_agents(self, owner_id: str) -> list[dict]:
        with session(self.db_path) as db:
            rows = db.execute(
                "SELECT agent_id, name, active, max_payment_minor, created_at FROM agents"
                " WHERE owner_id = ? ORDER BY created_at DESC, rowid DESC",
                (owner_id,),
            ).fetchall()
        return [{**dict(row), "active": bool(row["active"])} for row in rows]

    def revoke_agent(self, owner_id: str, agent_id: str) -> bool:
        with session(self.db_path) as db:
            cursor = db.execute(
                "UPDATE agents SET active = 0 WHERE owner_id = ? AND agent_id = ?", (owner_id, agent_id)
            )
        return cursor.rowcount == 1

    def set_agent_limit(self, owner_id: str, agent_id: str, max_payment_minor: int | None) -> bool:
        with session(self.db_path) as db:
            cursor = db.execute(
                "UPDATE agents SET max_payment_minor = ? WHERE owner_id = ? AND agent_id = ?",
                (max_payment_minor, owner_id, agent_id),
            )
        return cursor.rowcount == 1

    def agent_limit(self, owner_id: str, agent_id: str) -> int | None:
        agent = self.get_agent(owner_id, agent_id)
        return agent["max_payment_minor"] if agent else None


router = APIRouter(tags=["businesses and AI connections"])


class NewAgent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=80)
    max_payment_minor: int | None = Field(default=None, gt=0, lt=10**12)


class AgentLimit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    max_payment_minor: int | None = Field(gt=0, lt=10**12)


@router.get("/v1/me")
def me(request: Request, actor: Actor = Depends(require_owner)) -> dict:
    identity: Identity = request.app.state.identity
    owner = next((o for o in identity.owners() if o["owner_id"] == actor.owner_id), None)
    return {"owner_id": actor.owner_id, "name": owner["name"] if owner else actor.owner_id}


@router.get("/v1/agents")
def list_agents(request: Request, actor: Actor = Depends(require_owner)) -> dict:
    return {"agents": request.app.state.identity.list_agents(actor.owner_id)}


@router.post("/v1/agents", status_code=201)
def create_agent(body: NewAgent, request: Request, actor: Actor = Depends(require_owner)) -> dict:
    agent, token = request.app.state.identity.create_agent(actor.owner_id, body.name.strip(), body.max_payment_minor)
    request.app.state.activity.add(actor.owner_id, "agent_created", f"AI connection “{agent['name']}” created.")
    # The token is returned this once and cannot be read back.
    return {**agent, "token": token}


@router.patch("/v1/agents/{agent_id}")
def update_agent(agent_id: str, body: AgentLimit, request: Request, actor: Actor = Depends(require_owner)) -> dict:
    identity: Identity = request.app.state.identity
    if not identity.set_agent_limit(actor.owner_id, agent_id, body.max_payment_minor):
        raise HTTPException(404, "AI connection not found.")
    return identity.get_agent(actor.owner_id, agent_id)


@router.post("/v1/agents/{agent_id}/revoke")
def revoke_agent(agent_id: str, request: Request, actor: Actor = Depends(require_owner)) -> dict:
    identity: Identity = request.app.state.identity
    if not identity.revoke_agent(actor.owner_id, agent_id):
        raise HTTPException(404, "AI connection not found.")
    agent = identity.get_agent(actor.owner_id, agent_id)
    request.app.state.activity.add(actor.owner_id, "agent_revoked", f"AI connection “{agent['name']}” was switched off.")
    return agent
