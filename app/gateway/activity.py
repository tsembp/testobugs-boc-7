from pathlib import Path

from fastapi import APIRouter, Depends, Request

from gateway.auth import Actor, require_owner
from gateway.db import now_iso, session

router = APIRouter(prefix="/v1/activity", tags=["activity"])


class ActivityLog:
    """Append-only timeline per business. Never put tokens, codes or full account numbers in a summary."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = db_path

    def add(self, owner_id: str, kind: str, summary: str, proposal_id: str | None = None) -> None:
        with session(self.db_path) as db:
            db.execute(
                "INSERT INTO activity (owner_id, at, kind, summary, proposal_id) VALUES (?, ?, ?, ?, ?)",
                (owner_id, now_iso(), kind, summary, proposal_id),
            )

    def recent(self, owner_id: str, limit: int = 100) -> list[dict]:
        with session(self.db_path) as db:
            rows = db.execute(
                "SELECT at, kind, summary, proposal_id FROM activity WHERE owner_id = ? ORDER BY id DESC LIMIT ?",
                (owner_id, limit),
            ).fetchall()
        return [dict(row) for row in rows]


@router.get("")
def list_activity(request: Request, actor: Actor = Depends(require_owner)) -> dict:
    return {"activity": request.app.state.activity.recent(actor.owner_id)}
