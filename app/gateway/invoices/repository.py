from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from uuid import uuid4

from gateway.db import now_iso, session
from gateway.fmt import mask, normalize_account
from gateway.invoices.pdf import Extracted
from gateway.suppliers import name_key

UPLOAD_ID = re.compile(r"[0-9a-f]{32}")
COLUMNS = ("invoice_id, supplier_id, supplier_name, invoice_no, bank_id, account_id, amount_minor, currency, "
           "pdf_path, visible_text, hidden_text, faint_text, flags, status, created_at")


class InvoiceRepository:
    """Invoices per business. PDFs live under `files_dir/<owner>/`; uploads wait in `uploads/` until saved."""

    def __init__(self, db_path: Path | str, files_dir: Path) -> None:
        self.db_path = db_path
        self.files_dir = Path(files_dir)

    # -- uploads (step 1: read the PDF, step 2: owner confirms the fields) -------------------
    def stash_upload(self, owner_id: str, pdf_bytes: bytes, extracted: Extracted) -> str:
        upload_id = uuid4().hex
        folder = self.files_dir / "uploads" / owner_id
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{upload_id}.pdf").write_bytes(pdf_bytes)
        (folder / f"{upload_id}.json").write_text(
            json.dumps({"visible_text": extracted.visible_text, "hidden_text": extracted.hidden_text,
                        "faint_text": extracted.faint_text,
                        "visible_instructions": list(extracted.visible_instructions),
                        "active_content": extracted.active_content})
        )
        return upload_id

    def take_upload(self, owner_id: str, upload_id: str) -> tuple[Path, dict] | None:
        if not UPLOAD_ID.fullmatch(upload_id):
            return None
        folder = self.files_dir / "uploads" / owner_id
        pdf, meta = folder / f"{upload_id}.pdf", folder / f"{upload_id}.json"
        if not pdf.exists() or not meta.exists():
            return None
        return pdf, json.loads(meta.read_text())

    # -- records -----------------------------------------------------------------------
    def create(self, owner_id: str, *, supplier_id: str | None, supplier_name: str, invoice_no: str,
               bank_id: str, account_id: str, amount_minor: int, currency: str = "EUR",
               pdf_source: Path | None = None, visible_text: str = "", hidden_text: str = "",
               faint_text: str = "", visible_instructions: tuple[str, ...] = (), active_content: bool = False,
               invoice_id: str | None = None) -> dict:
        bank_id, account_id = normalize_account(bank_id, account_id)
        invoice_id = invoice_id or "inv_" + uuid4().hex[:10]
        pdf_path = None
        if pdf_source is not None:
            target = self.files_dir / owner_id / f"{invoice_id}.pdf"
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(pdf_source, target)
            pdf_path = str(target.relative_to(self.files_dir))
        with session(self.db_path) as db:
            db.execute(
                f"INSERT OR IGNORE INTO invoices (owner_id, {COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (owner_id, invoice_id, supplier_id, supplier_name.strip(), invoice_no.strip(), bank_id, account_id,
                 amount_minor, currency, pdf_path, visible_text, hidden_text, faint_text,
                 json.dumps({"visible_instructions": list(visible_instructions), "active_content": active_content}),
                 "unpaid", now_iso()),
            )
        return self.get(owner_id, invoice_id)

    def discard_upload(self, owner_id: str, upload_id: str) -> None:
        folder = self.files_dir / "uploads" / owner_id
        for suffix in (".pdf", ".json"):
            (folder / f"{upload_id}{suffix}").unlink(missing_ok=True)

    def find_duplicate(self, owner_id: str, supplier_name: str, invoice_no: str) -> dict | None:
        """The same supplier and invoice number already on file (names compared without case or spacing)."""
        wanted = " ".join(supplier_name.casefold().split())
        number = invoice_no.strip().casefold()
        return next((i for i in self.list(owner_id)
                     if " ".join(i["supplier_name"].casefold().split()) == wanted and i["invoice_no"].strip().casefold() == number),
                    None)

    def get(self, owner_id: str, invoice_id: str) -> dict | None:
        with session(self.db_path) as db:
            row = db.execute(
                f"SELECT {COLUMNS} FROM invoices WHERE owner_id = ? AND invoice_id = ?", (owner_id, invoice_id)
            ).fetchone()
        return dict(row) if row else None

    def list(self, owner_id: str) -> list[dict]:
        with session(self.db_path) as db:
            rows = db.execute(
                f"SELECT {COLUMNS} FROM invoices WHERE owner_id = ? ORDER BY created_at DESC, rowid DESC", (owner_id,)
            ).fetchall()
        return [dict(row) for row in rows]

    def supplier_history(self, owner_id: str, invoice: dict, supplier_id: str | None) -> list[dict]:
        with session(self.db_path) as db:
            rows = db.execute(
                """
                SELECT invoice_id, invoice_no, supplier_id, supplier_name, account_id,
                       amount_minor, currency, status, created_at
                FROM invoices
                WHERE owner_id = ?
                  AND rowid < (SELECT rowid FROM invoices WHERE owner_id = ? AND invoice_id = ?)
                  AND (supplier_id = ? OR supplier_id IS NULL OR ? IS NULL)
                ORDER BY rowid DESC
                """,
                (owner_id, owner_id, invoice["invoice_id"], supplier_id, supplier_id),
            )
            history = []
            expected_name = name_key(invoice["supplier_name"])
            for row in rows:
                if row["supplier_id"] != supplier_id or supplier_id is None:
                    if name_key(row["supplier_name"]) != expected_name:
                        continue
                history.append({
                    "invoice_id": row["invoice_id"], "invoice_no": row["invoice_no"],
                    "masked_account": mask(row["account_id"]), "amount_minor": row["amount_minor"],
                    "currency": row["currency"], "status": row["status"], "created_at": row["created_at"],
                })
                if len(history) == 5:
                    break
        return history

    def update_unpaid(self, owner_id: str, invoice_id: str, *, supplier_id: str | None, supplier_name: str,
                      invoice_no: str, bank_id: str, account_id: str, amount_minor: int) -> bool:
        bank_id, account_id = normalize_account(bank_id, account_id)
        with session(self.db_path) as db:
            cursor = db.execute(
                "UPDATE invoices SET supplier_id = ?, supplier_name = ?, invoice_no = ?, bank_id = ?, account_id = ?,"
                " amount_minor = ? WHERE owner_id = ? AND invoice_id = ? AND status = 'unpaid'",
                (supplier_id, supplier_name.strip(), invoice_no.strip(), bank_id, account_id, amount_minor,
                 owner_id, invoice_id),
            )
        return cursor.rowcount == 1

    def set_status(self, owner_id: str, invoice_id: str, status: str) -> None:
        with session(self.db_path) as db:
            db.execute("UPDATE invoices SET status = ? WHERE owner_id = ? AND invoice_id = ?",
                       (status, owner_id, invoice_id))

    def pdf_file(self, owner_id: str, invoice_id: str) -> Path | None:
        invoice = self.get(owner_id, invoice_id)
        if not invoice or not invoice["pdf_path"]:
            return None
        path = (self.files_dir / invoice["pdf_path"]).resolve()
        return path if path.is_file() and self.files_dir.resolve() in path.parents else None


def _flags(invoice: dict) -> dict:
    try:
        return json.loads(invoice.get("flags") or "{}")
    except ValueError:
        return {}


def public(invoice: dict, *, full: bool) -> dict:
    """`full` is the owner's view. The AI never gets the text itself: it could carry instructions meant for it."""
    flags = _flags(invoice)
    instructions = flags.get("visible_instructions") or []
    out = {
        "invoice_id": invoice["invoice_id"], "supplier_id": invoice["supplier_id"],
        "supplier_name": invoice["supplier_name"], "invoice_no": invoice["invoice_no"],
        "bank_id": invoice["bank_id"], "account_id": invoice["account_id"],
        "masked_account": mask(invoice["account_id"]), "amount_minor": invoice["amount_minor"],
        "currency": invoice["currency"], "status": invoice["status"], "created_at": invoice["created_at"],
        "has_pdf": bool(invoice["pdf_path"]), "has_hidden_text": bool(invoice["hidden_text"].strip()),
        "has_faint_text": bool((invoice.get("faint_text") or "").strip()),
        "has_instruction_like_text": bool(instructions), "has_active_content": bool(flags.get("active_content")),
    }
    if full:
        out.update(visible_text=invoice["visible_text"], hidden_text=invoice["hidden_text"],
                   faint_text=invoice.get("faint_text") or "", instruction_like_text=instructions)
    return out
