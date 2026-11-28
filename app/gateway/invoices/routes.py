import hashlib
import hmac
import time
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from gateway.auth import Actor, require_actor, require_owner
from gateway.fmt import eur, mask
from gateway.invoices import pdf, preview
from gateway.invoices.repository import InvoiceRepository, public

router = APIRouter(prefix="/v1/invoices", tags=["invoices"])
ATTACK_TEXT_WITHHELD = "Withheld from your AI on purpose. Open this invoice in Entoli to read it."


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


@router.get("/{invoice_id}/review")
def invoice_review(
    invoice_id: str, request: Request, actor: Annotated[Actor, Depends(require_actor)],
    proposal_id: str | None = None, reveal: bool = False,
) -> dict:
    # `reveal` is for the owner's card in an AI chat, through its card-only tool: it shows the exact hidden instruction
    # to the person. Every tool the AI itself can use still gets the withheld view.
    repo = request.app.state.invoices
    invoice = repo.get(actor.owner_id, invoice_id)
    if invoice is None:
        raise HTTPException(404, "Invoice not found.")
    supplier = request.app.state.suppliers.match(actor.owner_id, invoice["supplier_id"], invoice["supplier_name"])
    payment, duplicate, proposed = request.app.state.invoice_guard.review_evidence(
        actor.owner_id, invoice, proposal_id, for_agent=actor.agent_id is not None and not reveal)
    if proposal_id and payment is None:
        raise HTTPException(404, "Payment not found for this invoice.")

    fields = set()
    codes = {reason["code"] for reason in payment["reasons"]} if payment else set()
    if "SCAM_REPORTED" in codes:
        fields.add("account")
    if "UNUSUAL_AMOUNT" in codes:
        fields.add("amount")
    if supplier:
        if invoice["account_id"] != supplier["account_id"]:
            fields.add("account")
        if invoice["bank_id"] != supplier["bank_id"]:
            fields.add("bank")
        usual = supplier["avg_amount_minor"]
        if usual is not None and invoice["amount_minor"] > 2 * usual:
            fields.add("amount")
    if "DOESNT_MATCH_INVOICE" in codes:
        if proposed["recipient_account_id"].strip() != invoice["account_id"].strip():
            fields.add("account")
        if proposed["amount_minor"] != invoice["amount_minor"]:
            fields.add("amount")

    page_review = {"page_count": 0, "truncated": False, "findings": []}
    preview_unavailable = False
    if path := repo.pdf_file(actor.owner_id, invoice_id):
        try:
            page_review = preview.review_pages(path, fields)
        except pdf.UnreadablePdf:
            preview_unavailable = True

    findings = page_review["findings"]
    found_kinds = {finding["kind"] for finding in findings}
    fallback = {
        "account": mask(invoice["account_id"]), "bank": invoice["bank_id"],
        "amount": eur(invoice["amount_minor"]),
    }
    for kind in sorted(fields - found_kinds):
        findings.append({"kind": kind, "text": fallback[kind], "page": None, "box": None})
    if "hidden" not in found_kinds and invoice["hidden_text"]:
        findings.append({"kind": "hidden", "text": invoice["hidden_text"][:600], "page": None, "box": None})
    for field in ("supplier_name", "invoice_no", "bank_id", "account_id"):
        if preview.suspicious_invoice_text(invoice[field]):
            findings.append({"kind": "instruction", "text": invoice[field], "page": None, "box": None})
    if "instruction" not in {finding["kind"] for finding in findings}:
        lines = invoice["visible_text"].splitlines()
        for line, following in zip(lines, lines[1:] + [""]):
            if preview.suspicious_instruction(line) or preview.suspicious_instruction(f"{line} {following}"):
                findings.append({"kind": "instruction", "text": f"{line} {following}".strip()[:600],
                                 "page": None, "box": None})
                break

    if actor.agent_id is not None and not reveal:  # the owner's screens show attack text; the AI credential never receives it
        for finding in findings:
            if finding["kind"] in ("hidden", "instruction"):
                finding["text"] = ATTACK_TEXT_WITHHELD

    return {
        "invoice": public(invoice, full=False), "payment": payment, "duplicate": duplicate,
        "supplier": {key: supplier[key] for key in ("name", "masked_account", "avg_amount_minor")} if supplier else None,
        "history": repo.supplier_history(actor.owner_id, invoice, supplier["supplier_id"] if supplier else None),
        "preview_unavailable": preview_unavailable, **page_review,
    }


@router.get("/{invoice_id}/pages/{page_number}")
def invoice_page(
    invoice_id: str, page_number: int, request: Request, actor: Annotated[Actor, Depends(require_actor)],
) -> Response:
    path = request.app.state.invoices.pdf_file(actor.owner_id, invoice_id)
    if path is None:
        raise HTTPException(404, "No PDF stored for this invoice.")
    try:
        image = preview.render_page(path, page_number)
    except IndexError:
        raise HTTPException(404, "Invoice page not found.") from None
    except pdf.UnreadablePdf as error:
        raise HTTPException(422, str(error)) from None
    return Response(image, media_type="image/png")


@router.get("/{invoice_id}/pdf")
def invoice_pdf(invoice_id: str, request: Request, actor: Annotated[Actor, Depends(require_owner)]):
    path = request.app.state.invoices.pdf_file(actor.owner_id, invoice_id)
    if path is None:
        raise HTTPException(404, "No PDF stored for this invoice.")
    return FileResponse(path, media_type="application/pdf")


PDF_LINK_SECONDS = 600


def _pdf_signature(request: Request, owner_id: str, invoice_id: str, expires: int) -> str:
    message = f"{owner_id}|{invoice_id}|{expires}".encode()
    return hmac.new(request.app.state.pdf_link_key, message, hashlib.sha256).hexdigest()


@router.post("/{invoice_id}/pdf-link")
def invoice_pdf_link(invoice_id: str, request: Request, actor: Annotated[Actor, Depends(require_actor)]) -> dict:
    """A link that opens the stored PDF in a browser tab. A tab cannot send a login header, so the link is signed and
    expires in ten minutes. It is served on the owner's own address, like the owner screens."""
    if request.app.state.invoices.pdf_file(actor.owner_id, invoice_id) is None:
        raise HTTPException(404, "No PDF stored for this invoice.")
    expires = int(time.time()) + PDF_LINK_SECONDS
    signature = _pdf_signature(request, actor.owner_id, invoice_id, expires)
    base = request.app.state.owner_url
    return {"url": f"{base}/v1/invoices/{quote(invoice_id, safe='')}/pdf-open?o={quote(actor.owner_id, safe='')}"
                   f"&exp={expires}&sig={signature}", "expires_in_seconds": PDF_LINK_SECONDS}


@router.get("/{invoice_id}/pdf-open", include_in_schema=False)
def invoice_pdf_open(invoice_id: str, o: str, exp: int, sig: str, request: Request):
    valid = exp >= time.time() and hmac.compare_digest(sig, _pdf_signature(request, o, invoice_id, exp))
    path = request.app.state.invoices.pdf_file(o, invoice_id) if valid else None
    if path is None:
        raise HTTPException(404, "This link has expired. Open the invoice again from your chat.")
    return FileResponse(path, media_type="application/pdf", headers={"Cache-Control": "no-store"})
