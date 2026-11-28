"""Demo businesses and data. Everything here is synthetic."""

from pathlib import Path

from gateway import demo_data
from gateway.guard.scam import ScamList
from gateway.identity import Identity
from gateway.invoices import pdf
from gateway.invoices.repository import InvoiceRepository
from gateway.suppliers import SupplierRepository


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
