"""The owner's trusted supplier list. Only the owner can change it, never an invoice or an AI."""

from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from gateway.auth import Actor, require_owner
from gateway.db import now_iso, session
from gateway.fmt import mask, normalize_account


def name_key(name: str) -> str:
    return " ".join(name.casefold().split())


class SupplierRepository:
    def __init__(self, db_path: Path | str) -> None:
        self.db_path = db_path

    def list(self, owner_id: str) -> list[dict]:
        with session(self.db_path) as db:
            rows = db.execute(
                "SELECT supplier_id, name, bank_id, account_id, avg_amount_minor, created_at FROM suppliers"
                " WHERE owner_id = ? ORDER BY name",
                (owner_id,),
            ).fetchall()
        return [self._public(row) for row in rows]

    def get(self, owner_id: str, supplier_id: str) -> dict | None:
        with session(self.db_path) as db:
            row = db.execute(
                "SELECT supplier_id, name, bank_id, account_id, avg_amount_minor, created_at FROM suppliers"
                " WHERE owner_id = ? AND supplier_id = ?",
                (owner_id, supplier_id),
            ).fetchone()
        return self._public(row) if row else None

    def match(self, owner_id: str, supplier_id: str | None, name: str) -> dict | None:
        """The linked supplier, else a same-name supplier. Leaving the link empty cannot dodge the checks."""
        if supplier_id:
            found = self.get(owner_id, supplier_id)
            if found:
                return found
        wanted = name_key(name)
        return next((s for s in self.list(owner_id) if name_key(s["name"]) == wanted), None)

    def add(self, owner_id: str, *, name: str, bank_id: str, account_id: str, avg_amount_minor: int | None,
            supplier_id: str | None = None) -> dict:
        bank_id, account_id = normalize_account(bank_id, account_id)
        supplier_id = supplier_id or "sup_" + uuid4().hex[:10]
        with session(self.db_path) as db:
            db.execute(
                "INSERT OR IGNORE INTO suppliers (owner_id, supplier_id, name, bank_id, account_id, avg_amount_minor,"
                " created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (owner_id, supplier_id, name.strip(), bank_id, account_id, avg_amount_minor, now_iso()),
            )
        return self.get(owner_id, supplier_id)

    def update(self, owner_id: str, supplier_id: str, *, name: str, bank_id: str, account_id: str,
               avg_amount_minor: int | None) -> dict | None:
        bank_id, account_id = normalize_account(bank_id, account_id)
        with session(self.db_path) as db:
            cursor = db.execute(
                "UPDATE suppliers SET name = ?, bank_id = ?, account_id = ?, avg_amount_minor = ?"
                " WHERE owner_id = ? AND supplier_id = ?",
                (name.strip(), bank_id, account_id, avg_amount_minor, owner_id, supplier_id),
            )
        return self.get(owner_id, supplier_id) if cursor.rowcount else None

    @staticmethod
    def _public(row) -> dict:
        return {
            "supplier_id": row["supplier_id"], "name": row["name"], "bank_id": row["bank_id"],
            "account_id": row["account_id"], "masked_account": mask(row["account_id"]),
            "avg_amount_minor": row["avg_amount_minor"], "created_at": row["created_at"],
        }


class SupplierInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=120)
    bank_id: str = Field(min_length=1, max_length=40)
    account_id: str = Field(min_length=1, max_length=80)
    avg_amount_minor: int | None = Field(default=None, gt=0, lt=10**12)


router = APIRouter(prefix="/v1/suppliers", tags=["suppliers"])


@router.get("")
def list_suppliers(request: Request, actor: Actor = Depends(require_owner)) -> dict:
    return {"suppliers": request.app.state.suppliers.list(actor.owner_id)}


@router.post("", status_code=201)
def add_supplier(body: SupplierInput, request: Request, actor: Actor = Depends(require_owner)) -> dict:
    supplier = request.app.state.suppliers.add(actor.owner_id, **body.model_dump())
    request.app.state.activity.add(
        actor.owner_id, "supplier_added", f"Supplier {supplier['name']} added with account {supplier['masked_account']}."
    )
    return supplier


@router.put("/{supplier_id}")
def update_supplier(supplier_id: str, body: SupplierInput, request: Request,
                    actor: Actor = Depends(require_owner)) -> dict:
    repo: SupplierRepository = request.app.state.suppliers
    before = repo.get(actor.owner_id, supplier_id)
    updated = repo.update(actor.owner_id, supplier_id, **body.model_dump()) if before else None
    if updated is None:
        raise HTTPException(404, "Supplier not found.")
    if (before["bank_id"], before["account_id"]) != (updated["bank_id"], updated["account_id"]):
        request.app.state.activity.add(
            actor.owner_id, "supplier_account_changed",
            f"You changed {updated['name']}'s bank account from {before['masked_account']} to {updated['masked_account']}.",
        )
    return updated
