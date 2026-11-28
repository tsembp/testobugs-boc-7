from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

from gateway.auth import Actor, require_actor, require_owner
from gateway.fmt import eur, mask
from gateway.invoices import pdf
from gateway.invoices.repository import InvoiceRepository, public

router = APIRouter(prefix="/v1/invoices", tags=["invoices"])


class InvoiceInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    upload_id: str | None = Field(default=None, max_length=64)
    supplier_id: str | None = Field(default=None, max_length=40)
    supplier_name: str = Field(min_length=1, max_length=120)
    invoice_no: str = Field(min_length=1, max_length=60)
    bank_id: str = Field(min_length=1, max_length=40)
    account_id: str = Field(min_length=1, max_length=80)
    amount_minor: int = Field(gt=0, lt=10**12)
    currency: str = Field(default="EUR", pattern="^EUR$")


def _check_supplier(request: Request, owner_id: str, supplier_id: str | None) -> None:
    if supplier_id and request.app.state.suppliers.get(owner_id, supplier_id) is None:
        raise HTTPException(422, "Unknown supplier.")


@router.post("/extract")
async def extract_invoice(request: Request, actor: Annotated[Actor, Depends(require_owner)]) -> dict:
    """Step 1 of adding an invoice: send the raw PDF bytes (Content-Type: application/pdf)."""
    body = await request.body()
    try:
        extracted = pdf.extract(body)
    except pdf.UnreadablePdf as error:
        raise HTTPException(422, str(error)) from None
    upload_id = request.app.state.invoices.stash_upload(actor.owner_id, body, extracted)
    suppliers = request.app.state.suppliers
    guess = suppliers.match(actor.owner_id, None, extracted.prefill.get("supplier_name", ""))
    return {
        "upload_id": upload_id,
        "prefill": {**extracted.prefill, **({"supplier_id": guess["supplier_id"]} if guess else {})},
        "has_hidden_text": bool(extracted.hidden_text),
        "hidden_text": extracted.hidden_text,
        "faint_text": extracted.faint_text,
        "instruction_like_text": list(extracted.visible_instructions),
        "visible_text": extracted.visible_text,
    }


@router.post("/ingest")
async def ingest_invoice(request: Request, actor: Annotated[Actor, Depends(require_owner)]) -> dict:
    """Drop a PDF. From a saved supplier, with every field read cleanly, it is added without a manual check.

    Entoli reads the fields itself from the PDF, so nobody else (not an AI) can set the account or amount.
    Anything odd is still added and later blocked or held by the payment checks; the owner is only asked
    when the supplier is unknown or a field could not be read. A repeat of an invoice already on file is skipped.
    """
    body = await request.body()
    try:
        extracted = pdf.extract(body)
    except pdf.UnreadablePdf as error:
        raise HTTPException(422, str(error)) from None
    repo: InvoiceRepository = request.app.state.invoices
    suppliers = request.app.state.suppliers
    prefill = extracted.prefill
    supplier = suppliers.match(actor.owner_id, None, prefill.get("supplier_name", ""))
    missing = [name for name in ("invoice_no", "account_id", "amount_minor") if not prefill.get(name)]
    if supplier is not None and not missing:
        if repo.find_duplicate(actor.owner_id, supplier["name"], prefill["invoice_no"]):
            return {"status": "duplicate", "supplier_name": supplier["name"], "invoice_no": prefill["invoice_no"]}
        upload_id = repo.stash_upload(actor.owner_id, body, extracted)
        source, _ = repo.take_upload(actor.owner_id, upload_id)
        invoice = repo.create(
            actor.owner_id, supplier_id=supplier["supplier_id"], supplier_name=supplier["name"],
            invoice_no=prefill["invoice_no"], bank_id=prefill.get("bank_id") or supplier["bank_id"],
            account_id=prefill["account_id"], amount_minor=prefill["amount_minor"], pdf_source=source,
            visible_text=extracted.visible_text, hidden_text=extracted.hidden_text, faint_text=extracted.faint_text,
            visible_instructions=extracted.visible_instructions, active_content=extracted.active_content,
        )
        repo.discard_upload(actor.owner_id, upload_id)
        request.app.state.activity.add(
            actor.owner_id, "invoice_added",
            f"Invoice {invoice['invoice_no']} from {invoice['supplier_name']} was added automatically "
            f"({eur(invoice['amount_minor'])} to {mask(invoice['account_id'])}).",
        )
        return {"status": "added", "invoice": public(invoice, full=True)}
    upload_id = repo.stash_upload(actor.owner_id, body, extracted)
    return {
        "status": "needs_review", "upload_id": upload_id,
        "reason": "unknown_supplier" if supplier is None else "unreadable_fields",
        "prefill": {**prefill, **({"supplier_id": supplier["supplier_id"]} if supplier else {})},
        "has_hidden_text": bool(extracted.hidden_text), "hidden_text": extracted.hidden_text,
        "faint_text": extracted.faint_text, "instruction_like_text": list(extracted.visible_instructions),
        "visible_text": extracted.visible_text,
    }


@router.post("", status_code=201)
def add_invoice(body: InvoiceInput, request: Request, actor: Annotated[Actor, Depends(require_owner)]) -> dict:
    """Step 2: the owner confirms the fields. Hidden text comes from the stored upload, never from the client."""
    _check_supplier(request, actor.owner_id, body.supplier_id)
    repo: InvoiceRepository = request.app.state.invoices
    source, visible, hidden, faint, instructions, active = None, "", "", "", (), False
    if body.upload_id:
        taken = repo.take_upload(actor.owner_id, body.upload_id)
        if taken is None:
            raise HTTPException(422, "Upload not found. Upload the PDF again.")
        source, meta = taken
        visible, hidden = meta["visible_text"], meta["hidden_text"]
        faint, instructions = meta.get("faint_text", ""), tuple(meta.get("visible_instructions", ()))
        active = bool(meta.get("active_content", False))
    invoice = repo.create(
        actor.owner_id, supplier_id=body.supplier_id, supplier_name=body.supplier_name, invoice_no=body.invoice_no,
        bank_id=body.bank_id, account_id=body.account_id, amount_minor=body.amount_minor,
        pdf_source=source, visible_text=visible, hidden_text=hidden, faint_text=faint,
        visible_instructions=instructions, active_content=active,
    )
    if body.upload_id:
        repo.discard_upload(actor.owner_id, body.upload_id)
    request.app.state.activity.add(
        actor.owner_id, "invoice_added",
        f"Invoice {invoice['invoice_no']} from {invoice['supplier_name']} added "
        f"({eur(invoice['amount_minor'])} to {mask(invoice['account_id'])}).",
    )
    return public(invoice, full=True)


@router.put("/{invoice_id}")
def edit_invoice(invoice_id: str, body: InvoiceInput, request: Request,
                 actor: Annotated[Actor, Depends(require_owner)]) -> dict:
    _check_supplier(request, actor.owner_id, body.supplier_id)
    repo: InvoiceRepository = request.app.state.invoices
    if repo.get(actor.owner_id, invoice_id) is None:
        raise HTTPException(404, "Invoice not found.")
    fields = body.model_dump(exclude={"upload_id", "currency"})
    if not repo.update_unpaid(actor.owner_id, invoice_id, **fields):
        raise HTTPException(409, "Only unpaid invoices can be edited.")
    return public(repo.get(actor.owner_id, invoice_id), full=True)


@router.get("")
def list_invoices(request: Request, actor: Annotated[Actor, Depends(require_actor)]) -> dict:
    invoices = request.app.state.invoices.list(actor.owner_id)
    return {"invoices": [public(i, full=False) for i in invoices]}


@router.get("/{invoice_id}")
def read_invoice(invoice_id: str, request: Request, actor: Annotated[Actor, Depends(require_actor)]) -> dict:
    invoice = request.app.state.invoices.get(actor.owner_id, invoice_id)
    if invoice is None:
        raise HTTPException(404, "Invoice not found.")
    return public(invoice, full=actor.agent_id is None)


@router.get("/{invoice_id}/pdf")
def invoice_pdf(invoice_id: str, request: Request, actor: Annotated[Actor, Depends(require_owner)]):
    path = request.app.state.invoices.pdf_file(actor.owner_id, invoice_id)
    if path is None:
        raise HTTPException(404, "No PDF stored for this invoice.")
    return FileResponse(path, media_type="application/pdf")
