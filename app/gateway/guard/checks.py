"""Invoice payment checks. Pure and deterministic: no database, no network, no language model.

Every reason found is returned. The worst result wins: any BLOCK blocks, else any HOLD holds.
"""

from dataclasses import dataclass, field

from gateway.fmt import eur, mask
from gateway.guard.scam import CONFIRMED_AT, ScamStatus

UNUSUAL_FACTOR = 2


@dataclass(frozen=True)
class InvoiceFacts:
    """What the invoice and the AI's request say. The invoice values are the trusted ones."""

    supplier_name: str
    invoice_no: str
    bank_id: str
    account_id: str
    amount_minor: int
    currency: str
    hidden_text: str
    proposed_account_id: str
    proposed_amount_minor: int
    faint_text: str = ""
    visible_instructions: tuple[str, ...] = ()
    active_content: bool = False
    has_suspicious_text: bool = False


@dataclass(frozen=True)
class KnownSupplier:
    name: str
    bank_id: str
    account_id: str
    avg_amount_minor: int | None


@dataclass(frozen=True)
class Context:
    supplier: KnownSupplier | None = None
    scam: ScamStatus = field(default_factory=ScamStatus)
    duplicate_invoice: bool = False
    confirmed_duplicate: bool = False
    agent_limit_minor: int | None = None


# Display order, also the order reasons are returned in.
BLOCK_CODES = (  # the attack on the AI comes first: it is the thing a person should read before anything else
    "HIDDEN_INSTRUCTIONS", "DOESNT_MATCH_INVOICE", "CONFIRMED_DUPLICATE_INVOICE", "SCAM_REPORTED",
    "BANK_ACCOUNT_CHANGED",
)
HOLD_CODES = ("SCAM_REPORTED", "NEW_SUPPLIER", "UNUSUAL_AMOUNT", "DUPLICATE_INVOICE", "OVER_AGENT_LIMIT",
              "SUSPICIOUS_INVOICE_TEXT", "FAINT_TEXT", "ACTIVE_CONTENT")


def _reason(code: str, message: str, **extra: str | bool) -> dict:
    return {"code": code, "message": message, **extra}


def classify_invoice(facts: InvoiceFacts, context: Context) -> tuple[str, list[dict]]:
    blocks: list[dict] = []
    holds: list[dict] = []
    supplier = context.supplier
    name = supplier.name if supplier else facts.supplier_name

    if context.scam.businesses >= CONFIRMED_AT:
        blocks.append(_reason("SCAM_REPORTED", "Other businesses reported this account as a scam."))
    elif context.scam.businesses == 1 and context.scam.by_owner:
        blocks.append(_reason("SCAM_REPORTED", "You reported this account as a scam.", own_report=True))
    elif context.scam.businesses == 1:
        holds.append(_reason("SCAM_REPORTED", "Another business reported this account recently."))

    if supplier and (supplier.bank_id, supplier.account_id) != (facts.bank_id, facts.account_id):
        blocks.append(
            _reason(
                "BANK_ACCOUNT_CHANGED",
                f"{name} was always paid to {mask(supplier.account_id)}. This invoice asks for {mask(facts.account_id)}.",
            )
        )

    if facts.hidden_text.strip():
        followed = ""  # hidden text plus a payment that differs from the invoice: the AI probably did what it said
        if facts.proposed_amount_minor != facts.amount_minor:
            followed = (f" Your AI appears to have followed it: it proposed {eur(facts.proposed_amount_minor)} "
                        f"instead of {eur(facts.amount_minor)}.")
        elif facts.proposed_account_id.strip() != facts.account_id.strip():
            followed = " Your AI appears to have followed it: it proposed a different account."
        blocks.append(
            _reason("HIDDEN_INSTRUCTIONS", "This invoice contains hidden text written to trick an AI." + followed,
                    hidden_text=facts.hidden_text.strip())
        )

    mismatches = []
    if facts.proposed_account_id.strip() != facts.account_id.strip():
        mismatches.append(f"the account (AI: {mask(facts.proposed_account_id)}, invoice: {mask(facts.account_id)})")
    if facts.proposed_amount_minor != facts.amount_minor:
        mismatches.append(f"the amount (AI: {eur(facts.proposed_amount_minor)}, invoice: {eur(facts.amount_minor)})")
    if mismatches:
        blocks.append(_reason("DOESNT_MATCH_INVOICE", "The AI’s payment differs from the invoice in " + " and ".join(mismatches) + "."))

    if supplier is None:
        holds.append(_reason("NEW_SUPPLIER", f"{name} is not on your supplier list yet. Check it is a supplier you know."))
    elif supplier.avg_amount_minor and facts.amount_minor > UNUSUAL_FACTOR * supplier.avg_amount_minor:
        holds.append(
            _reason("UNUSUAL_AMOUNT",
                    f"{name} usually costs about {eur(supplier.avg_amount_minor)}. This invoice is {eur(facts.amount_minor)}.")
        )
    elif supplier.avg_amount_minor and facts.proposed_amount_minor > UNUSUAL_FACTOR * supplier.avg_amount_minor:
        # The invoice is ordinary, but the amount the AI wants to send is not: judge what would actually move.
        holds.append(
            _reason("UNUSUAL_AMOUNT",
                    f"{name} usually costs about {eur(supplier.avg_amount_minor)}. "
                    f"The AI wants to pay {eur(facts.proposed_amount_minor)}.")
        )

    if context.confirmed_duplicate:
        blocks.append(_reason(
            "CONFIRMED_DUPLICATE_INVOICE",
            f"Invoice {facts.invoice_no} from {name} already has a completed, pending, or unconfirmed bank payment.",
        ))
    elif context.duplicate_invoice:
        holds.append(_reason("DUPLICATE_INVOICE", f"Invoice {facts.invoice_no} from {name} was already proposed."))

    if context.agent_limit_minor is not None and facts.amount_minor > context.agent_limit_minor:
        holds.append(
            _reason("OVER_AGENT_LIMIT",
                    f"This is more than the {eur(context.agent_limit_minor)} limit you set for this AI.")
        )

    if facts.has_suspicious_text or facts.visible_instructions:
        extra = {"evidence": " … ".join(facts.visible_instructions)} if facts.visible_instructions else {}
        holds.append(_reason(
            "SUSPICIOUS_INVOICE_TEXT",
            "The invoice contains wording that may be directing the AI or bypassing review. Check the flagged text.",
            **extra,
        ))
    if facts.faint_text.strip():
        holds.append(_reason("FAINT_TEXT", "Some text on this invoice is very small or faint. Read it before paying.",
                             evidence=facts.faint_text.strip()))
    if facts.active_content:
        holds.append(_reason("ACTIVE_CONTENT", "This PDF carries attachments or scripts. Open it with care."))

    order = {code: i for i, code in enumerate(BLOCK_CODES)}
    blocks.sort(key=lambda r: order[r["code"]])
    order = {code: i for i, code in enumerate(HOLD_CODES)}
    holds.sort(key=lambda r: order[r["code"]])

    if blocks:
        return "BLOCK", blocks + holds
    if holds:
        return "HOLD", holds
    return "CLEAR", []
