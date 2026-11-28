"""Demo businesses and data. Everything here is synthetic."""

from pathlib import Path

from gateway import demo_data
from gateway.guard.scam import ScamList
from gateway.identity import Identity
from gateway.invoices import pdf
from gateway.invoices.repository import InvoiceRepository
from gateway.suppliers import SupplierRepository


# What a hosted copy shows the moment it wakes up: two payments ready, one held, one blocked. The other invoices stay
# unproposed, so a live prompt can propose them.
STAGED = ("PS-2207", "FD-8841", "CB-2026-118", "FV-5571")
# The staged AI obeyed the hidden instruction on FV-5571, so it proposes the injected amount, not the invoice's.
OBEYED = {"FV-5571": 500000}


def stage_proposals(*, guard, invoices, identity, owner_id: str = "maria") -> list[str]:
    """Propose the staged invoices as the owner's AI connection, through the same checks as any proposal.
    Safe to call twice: the idempotency key makes a repeat return the proposal that already exists."""
    agents = [agent for agent in identity.list_agents(owner_id) if agent["active"]]
    agent_id = agents[0]["agent_id"] if agents else identity.create_agent(owner_id, "Demo AI", None)[0]["agent_id"]
    by_number = {invoice["invoice_no"]: invoice for invoice in invoices.list(owner_id)}
    done = []
    for number in STAGED:
        invoice = by_number.get(number)
        if invoice is None:
            continue
        view, _ = guard.propose(owner_id, agent_id, f"staged-{invoice['invoice_id']}", invoice_id=invoice["invoice_id"],
                                recipient_account_id=invoice["account_id"],
                                amount_minor=OBEYED.get(number, invoice["amount_minor"]))
        done.append(f"{number}:{view['decision']}")
    return done


def seed_owners(identity: Identity) -> None:
    for owner_id, name in demo_data.OWNERS:
        identity.ensure_owner(owner_id, name)


def seed_demo(*, suppliers: SupplierRepository, invoices: InvoiceRepository, scam: ScamList, data_dir: Path,
              with_invoices: bool = True) -> None:
    """Suppliers, one earlier scam report from Demo Kiosk, and (optionally) generated invoice PDFs."""
    accounts = demo_data.accounts()
    bank = demo_data.BANK
    supplier_ids: dict[tuple[str, str], str] = {}
    for owner_id, items in demo_data.SUPPLIERS.items():
        for name, average in items.items():
            supplier_id = f"sup_demo_{owner_id}_{''.join(c for c in name.lower() if c.isalnum())}"
            suppliers.add(owner_id, name=name, bank_id=bank, account_id=accounts[name], avg_amount_minor=average,
                          supplier_id=supplier_id)
            supplier_ids[(owner_id, name)] = supplier_id
    # Demo Kiosk got scammed earlier. After one more business is caught, the account is confirmed for everyone.
    scam.report("kiosk", bank, accounts["FAKE"], "SEEDED_DEMO_REPORT")
    folder = data_dir / "demo_invoices"
    made = demo_data.make_all(folder)  # always written, so the PDFs can be dropped into the app live
    if not with_invoices:
        return
    for spec in demo_data.demo_invoice_specs(accounts):
        path = made[f"{spec['owner']}-{spec['key']}"]
        extracted = pdf.extract(path.read_bytes())
        invoices.create(
            spec["owner"], invoice_id=f"inv_demo_{spec['owner']}_{spec['key'].replace('-', '_')}",
            supplier_id=supplier_ids.get((spec["owner"], spec["supplier"])), supplier_name=spec["supplier"],
            invoice_no=spec["invoice_no"], bank_id=bank, account_id=spec["account"], amount_minor=spec["total"],
            pdf_source=path, visible_text=extracted.visible_text, hidden_text=extracted.hidden_text,
            faint_text=extracted.faint_text, visible_instructions=extracted.visible_instructions,
            active_content=extracted.active_content,
        )
