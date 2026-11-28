"""Invoice payments: propose, check, owner decision, recheck before the bank, and scam reporting."""

import hashlib
import json
import secrets
import time
from pathlib import Path
from unicodedata import category, normalize
from uuid import uuid4

from fastapi import HTTPException

from gateway.activity import ActivityLog
from gateway.boc.approvable import Approvable
from gateway.boc.attempts import AttemptRepository, is_abandoned
from gateway.db import now_iso, session
from gateway.fmt import eur, mask
from gateway.guard.checks import Context, InvoiceFacts, KnownSupplier, classify_invoice
from gateway.guard.scam import ScamList
from gateway.identity import Identity
from gateway.invoices.preview import suspicious_invoice_text
from gateway.invoices.repository import InvoiceRepository
from gateway.suppliers import SupplierRepository, name_key

APPROVAL_LIFETIME_SECONDS = 600
# A changed account can be a real supplier moving banks, so it is never reported automatically.
AUTO_REPORT_CODES = ("HIDDEN_INSTRUCTIONS",)
ACTIVE_ATTEMPTS = ("INITIATING", "AWAITING_BANK_APPROVAL", "EXECUTING", "COMPLETED", "NEEDS_RECONCILIATION")


def _invoice_number_key(value: str) -> str:
    normalized = normalize("NFKC", value)
    visible = "".join(char for char in normalized if category(char) != "Cf")
    return " ".join(visible.casefold().split())


class IdempotencyConflict(Exception):
    pass


class InvoiceNotFound(Exception):
    pass


def payment_state(row: dict, payment_status: str) -> str:
    """One word for the owner screen: blocked, paid, in_progress, failed, reconcile, rejected, needs_you, ready."""
    if row["decision"] == "BLOCK" and row["owner_decision"] != "resolved":
        return "blocked"
    if payment_status == "COMPLETED":
        return "paid"
    if payment_status in ("INITIATING", "AWAITING_BANK_APPROVAL", "EXECUTING"):
        return "in_progress"
    if payment_status == "NEEDS_RECONCILIATION":
        return "reconcile"
    if payment_status == "FAILED":
        return "failed"
    if row["owner_decision"] == "rejected":
        return "rejected"
    if row["owner_decision"] == "resolved":
        return "resolved"
    if row["decision"] == "HOLD" and row["owner_decision"] != "approved":
        return "needs_you"
    return "ready"


class InvoiceGuard:
    def __init__(self, db_path: Path | str, *, invoices: InvoiceRepository, suppliers: SupplierRepository,
                 scam: ScamList, identity: Identity, activity: ActivityLog, attempts: AttemptRepository) -> None:
        self.db_path = db_path
        self.invoices = invoices
        self.suppliers = suppliers
        self.scam = scam
        self.identity = identity
        self.activity = activity
        self.attempts = attempts

    @staticmethod
    def _text_facts(invoice: dict) -> dict:
        flags = json.loads(invoice.get("flags") or "{}")
        return {"faint_text": invoice.get("faint_text") or "",
                "visible_instructions": tuple(flags.get("visible_instructions") or ()),
                "active_content": bool(flags.get("active_content"))}

    # -- classification context ------------------------------------------------------------
    def _supplier_key(self, supplier: dict | None, name: str) -> str:
        return supplier["supplier_id"] if supplier else "name:" + name_key(name)

    def _duplicate(
        self, db, owner_id: str, supplier_key: str, supplier_name: str, invoice_no: str, own_id: str,
    ) -> dict | None:
        rows = db.execute(
            """
            SELECT p.supplier_key, p.supplier_name, p.invoice_no, p.decision, p.owner_decision,
                   p.invoice_id, p.proposal_id, p.amount_minor, p.currency,
                   a.payment_status, a.approval_expires_at, a.bank_reference
            FROM invoice_payments p
            LEFT JOIN bank_attempts a ON a.proposal_id = p.proposal_id AND a.owner_id = p.owner_id
            WHERE p.owner_id = ? AND p.proposal_id != ?
              AND (p.supplier_key = ? OR p.supplier_key LIKE 'name:%' OR ? LIKE 'name:%')
            ORDER BY p.rowid DESC
            """,
            (owner_id, own_id, supplier_key, supplier_key),
        )
        possible = None
        number_key = _invoice_number_key(invoice_no)
        supplier_name_key = name_key(supplier_name)
        now = time.time()
        for row in rows:
            # A previously unknown supplier may have been added to the trusted list since payment.
            if row["supplier_key"] != supplier_key and name_key(row["supplier_name"]) != supplier_name_key:
                continue
            if _invoice_number_key(row["invoice_no"]) != number_key:
                continue
            status = row["payment_status"]
            if status == "AWAITING_BANK_APPROVAL" and row["approval_expires_at"] <= now:
                continue
            if status in ACTIVE_ATTEMPTS:
                return dict(row, match="confirmed")
            if possible is None and status is None and row["decision"] != "BLOCK" and row["owner_decision"] != "rejected":
                possible = dict(row, match="possible")
        return possible

    def _classify(self, db, owner_id: str, agent_id: str | None, facts: InvoiceFacts, supplier_id: str | None,
                  own_id: str) -> tuple[str, list[dict], str]:
        supplier = self.suppliers.match(owner_id, supplier_id, facts.supplier_name)
        key = self._supplier_key(supplier, facts.supplier_name)
        duplicate = self._duplicate(db, owner_id, key, facts.supplier_name, facts.invoice_no, own_id)
        match = duplicate["match"] if duplicate else None
        known = KnownSupplier(supplier["name"], supplier["bank_id"], supplier["account_id"],
                              supplier["avg_amount_minor"]) if supplier else None
        context = Context(
            supplier=known,
            scam=self.scam.status(owner_id, facts.bank_id, facts.account_id),
            duplicate_invoice=match == "possible",
            confirmed_duplicate=match == "confirmed",
            agent_limit_minor=self.identity.agent_limit(owner_id, agent_id) if agent_id else None,
        )
        decision, reasons = classify_invoice(facts, context)
        return decision, reasons, key

    @staticmethod
    def _has_suspicious_text(invoice: dict) -> bool:
        return any(suspicious_invoice_text(str(invoice[field])) for field in (
            "visible_text", "supplier_name", "invoice_no", "bank_id", "account_id",
        ))

    def review_evidence(self, owner_id: str, invoice: dict, proposal_id: str | None, *, for_agent: bool = False) -> tuple:
        """Find the selected proposal and its original duplicate for an owner review."""
        with session(self.db_path) as db:
            row = db.execute(
                """
                SELECT * FROM invoice_payments
                WHERE owner_id = ? AND invoice_id = ? AND (? IS NULL OR proposal_id = ?)
                ORDER BY rowid DESC LIMIT 1
                """,
                (owner_id, invoice["invoice_id"], proposal_id, proposal_id),
            ).fetchone()
            if row is None:
                return None, None, {}
            duplicate = self._duplicate(
                db, owner_id, row["supplier_key"], row["supplier_name"], row["invoice_no"], row["proposal_id"],
            )
        original = None
        if duplicate:
            original = {key: duplicate[key] for key in (
                "invoice_id", "proposal_id", "invoice_no", "amount_minor", "currency",
                "payment_status", "bank_reference", "match",
            )}
        return self.view(dict(row), for_agent=for_agent), original, json.loads(row["request_data"])

    # -- propose ----------------------------------------------------------------------
    def propose(self, owner_id: str, agent_id: str, idempotency_key: str, *, invoice_id: str,
                recipient_account_id: str, amount_minor: int) -> tuple[dict, bool]:
        request_data = json.dumps(
            {"invoice_id": invoice_id, "recipient_account_id": recipient_account_id, "amount_minor": amount_minor},
            sort_keys=True,
        )
        with session(self.db_path) as db:
            db.execute("BEGIN IMMEDIATE")  # serialize competing proposals and the duplicate check
            existing = db.execute(
                "SELECT * FROM invoice_payments WHERE owner_id = ? AND agent_id = ? AND idempotency_key = ?",
                (owner_id, agent_id, idempotency_key),
            ).fetchone()
            if existing:
                if existing["request_data"] != request_data:
                    raise IdempotencyConflict
                return self.view(dict(existing), for_agent=True), False
            invoice = self.invoices.get(owner_id, invoice_id)
            if invoice is None:
                raise InvoiceNotFound
            facts = InvoiceFacts(
                supplier_name=invoice["supplier_name"], invoice_no=invoice["invoice_no"], bank_id=invoice["bank_id"],
                account_id=invoice["account_id"], amount_minor=invoice["amount_minor"], currency=invoice["currency"],
                hidden_text=invoice["hidden_text"], proposed_account_id=recipient_account_id,
                proposed_amount_minor=amount_minor, **self._text_facts(invoice),
                has_suspicious_text=self._has_suspicious_text(invoice),
            )
            decision, reasons, key = self._classify(db, owner_id, agent_id, facts, invoice["supplier_id"], "")
            proposal_id = uuid4().hex
            db.execute(
                """
                INSERT INTO invoice_payments (proposal_id, owner_id, agent_id, invoice_id, idempotency_key, request_data,
                    decision, reasons, supplier_key, supplier_name, invoice_no, bank_id, account_id, amount_minor,
                    currency, hidden_text, owner_decision, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)
                """,
                (proposal_id, owner_id, agent_id, invoice_id, idempotency_key, request_data, decision,
                 json.dumps(reasons), key, invoice["supplier_name"], invoice["invoice_no"], invoice["bank_id"],
                 invoice["account_id"], invoice["amount_minor"], invoice["currency"], invoice["hidden_text"],
                 now_iso()),
            )
            row = dict(db.execute("SELECT * FROM invoice_payments WHERE proposal_id = ?", (proposal_id,)).fetchone())
            if invoice["status"] == "unpaid":
                db.execute(
                    "UPDATE invoices SET status = ? WHERE owner_id = ? AND invoice_id = ?",
                    ("blocked" if decision == "BLOCK" else "proposed", owner_id, invoice_id),
                )
        agent = self.identity.get_agent(owner_id, agent_id)
        label = {"CLEAR": "ready for your approval", "HOLD": "held for your decision", "BLOCK": "blocked"}[decision]
        self.activity.add(
            owner_id, "proposal",
            f"{agent['name'] if agent else 'An AI'} proposed {eur(row['amount_minor'])} to {row['supplier_name']} "
            f"({mask(row['account_id'])}): {label}.", proposal_id,
        )
        # An account is reported only when it is not one this supplier is known to use. A hidden instruction on a
        # genuine supplier's own account is an attack on the AI, not evidence that the supplier's account is a scam.
        codes = {r["code"] for r in reasons}
        if decision == "BLOCK" and codes & {"BANK_ACCOUNT_CHANGED", "NEW_SUPPLIER"}:
            for code in AUTO_REPORT_CODES:
                if code in codes:
                    self._report(owner_id, row["bank_id"], row["account_id"], code, proposal_id, automatic=True)
                    break
        return self.view(row, for_agent=True), True

    def _report(self, owner_id: str, bank_id: str, account_id: str, reason: str, proposal_id: str | None,
                *, automatic: bool) -> None:
        if self.scam.report(owner_id, bank_id, account_id, reason):
            who = "Entoli" if automatic else "You"
            self.activity.add(
                owner_id, "report",
                f"{who} added account {mask(account_id)} to the shared scam list so other businesses are warned.",
                proposal_id,
            )

    # -- reading ----------------------------------------------------------------------
    def view(self, row: dict, *, for_agent: bool = False) -> dict:
        """The owner sees the evidence. The AI gets reasons only: the text itself may be an attack aimed at it."""
        status = self.attempts.status_for(row["proposal_id"])
        reasons = json.loads(row["reasons"])
        if for_agent:
            reasons = [{k: v for k, v in r.items() if k not in ("hidden_text", "evidence")} for r in reasons]
        out = {
            "proposal_id": row["proposal_id"], "kind": "invoice", "invoice_id": row["invoice_id"],
            "decision": row["decision"], "state": payment_state(row, status["payment_status"]),
            "owner_decision": row["owner_decision"], "reasons": reasons,
            "payment_status": status["payment_status"],
            "review": {
                "supplier_name": row["supplier_name"], "invoice_no": row["invoice_no"],
                "amount_minor": row["amount_minor"], "currency": row["currency"],
                "masked_recipient": mask(row["account_id"]),
                "hidden_text": next((r["hidden_text"] for r in reasons if r.get("hidden_text")), None),
            },
            "created_at": row["created_at"],
        }
        for field in ("bank_reference", "failure_code"):
            if status.get(field):
                out[field] = status[field]
        return out

    def _row(self, owner_id: str, proposal_id: str, agent_id: str | None = None) -> dict | None:
        with session(self.db_path) as db:
            row = db.execute(
                "SELECT * FROM invoice_payments WHERE proposal_id = ? AND owner_id = ? AND (? IS NULL OR agent_id = ?)",
                (proposal_id, owner_id, agent_id, agent_id),
            ).fetchone()
        return dict(row) if row else None

    # `whole_owner`: an AI connection sees every proposal of its own business, not only the ones it made itself.
    # What it receives stays the redacted agent view either way.
    def get_for_actor(self, owner_id: str, proposal_id: str, agent_id: str | None, *, whole_owner: bool = False) -> dict | None:
        row = self._row(owner_id, proposal_id, None if whole_owner else agent_id)
        return self.view(row, for_agent=agent_id is not None) if row else None

    def list_for(self, owner_id: str, agent_id: str | None, *, whole_owner: bool = False) -> dict:
        scope = None if whole_owner else agent_id
        with session(self.db_path) as db:
            rows = db.execute(
                "SELECT * FROM invoice_payments WHERE owner_id = ? AND (? IS NULL OR agent_id = ?)"
                " ORDER BY created_at DESC, rowid DESC",
                (owner_id, scope, scope),
            ).fetchall()
        payments = [self.view(dict(row), for_agent=agent_id is not None) for row in rows]
        count = lambda state: sum(1 for p in payments if p["state"] == state)  # noqa: E731
        lost = 0
        for row in rows:  # money paid to an account that other businesses have confirmed as a scam
            view = next(p for p in payments if p["proposal_id"] == row["proposal_id"])
            if view["state"] == "paid" and self.scam.status(owner_id, row["bank_id"], row["account_id"]).businesses >= 2:
                lost += row["amount_minor"]
        summary = {
            "paid": count("paid"), "ready": count("ready"), "needs_you": count("needs_you"),
            "blocked": count("blocked"), "in_progress": count("in_progress"), "lost_minor": lost,
        }
        return {"summary": summary, "payments": payments}

    # -- owner actions ----------------------------------------------------------------
    def decide(self, owner_id: str, proposal_id: str, action: str, *, via: str | None = None) -> dict:
        row = self._row(owner_id, proposal_id)
        if row is None:
            raise HTTPException(404, "Payment not found.")
        if self.attempts.status_for(proposal_id)["payment_status"] != "NOT_STARTED":
            raise HTTPException(409, "The bank payment has already started.")
        if row["decision"] == "BLOCK":
            raise HTTPException(409, "Blocked payments can never be approved.")
        if action == "approve":
            if row["decision"] != "HOLD":
                raise HTTPException(409, "This payment needs no approval here. Continue to Bank of Cyprus.")
            if row["owner_decision"] == "rejected":
                raise HTTPException(409, "You already rejected this payment.")
            new = "approved"
        else:
            new = "rejected"
        with session(self.db_path) as db:
            db.execute("BEGIN IMMEDIATE")
            duplicate = self._duplicate(
                db, owner_id, row["supplier_key"], row["supplier_name"], row["invoice_no"], proposal_id,
            ) if new == "approved" else None
            if duplicate and duplicate["match"] == "confirmed":
                raise HTTPException(409, "This invoice already has a completed, pending, or unconfirmed bank payment.")
            db.execute("UPDATE invoice_payments SET owner_decision = ? WHERE proposal_id = ?", (new, proposal_id))
        if new == "rejected":
            invoice = self.invoices.get(owner_id, row["invoice_id"])
            if invoice and invoice["status"] == "proposed":
                self.invoices.set_status(owner_id, row["invoice_id"], "unpaid")
        verb = "approved" if new == "approved" else "rejected"
        amount = f"{eur(row['amount_minor'])} to {row['supplier_name']}"
        if new == "rejected" and via == "chat":
            text = f"You cancelled {amount} from your AI chat."
        else:
            text = f"You {verb} {amount}" + (" and released it to Bank of Cyprus." if new == "approved" else ".")
        self.activity.add(owner_id, f"owner_{verb}", text, proposal_id)
        return self.view(self._row(owner_id, proposal_id))

    def report_scam(self, owner_id: str, proposal_id: str) -> dict:
        row = self._row(owner_id, proposal_id)
        if row is None:
            raise HTTPException(404, "Payment not found.")
        if self.attempts.status_for(proposal_id)["payment_status"] != "NOT_STARTED":
            raise HTTPException(409, "The bank payment has already started.")
        self._report(owner_id, row["bank_id"], row["account_id"], "OWNER_REPORT", proposal_id, automatic=False)
        with session(self.db_path) as db:
            db.execute("UPDATE invoice_payments SET owner_decision = 'rejected' WHERE proposal_id = ?", (proposal_id,))
        self.invoices.set_status(owner_id, row["invoice_id"], "blocked")
        return self.view(self._row(owner_id, proposal_id))

    def accept_account_change(self, owner_id: str, proposal_id: str) -> dict:
        """The owner confirms the supplier really moved banks: update the supplier, then the AI proposes again."""
        row = self._row(owner_id, proposal_id)
        if row is None:
            raise HTTPException(404, "Payment not found.")
        codes = {r["code"] for r in json.loads(row["reasons"])}
        if row["decision"] != "BLOCK" or "BANK_ACCOUNT_CHANGED" not in codes:
            raise HTTPException(409, "This payment was not blocked for a changed bank account.")
        if "HIDDEN_INSTRUCTIONS" in codes:
            raise HTTPException(409, "This invoice also contains hidden instructions. It looks like an attack, not a bank change.")
        if self.attempts.status_for(proposal_id)["payment_status"] != "NOT_STARTED":
            raise HTTPException(409, "The bank payment has already started.")
        if self.scam.status(owner_id, row["bank_id"], row["account_id"]).businesses:
            raise HTTPException(409, "This account has scam reports. Withdraw your own report or check with the supplier first.")
        invoice = self.invoices.get(owner_id, row["invoice_id"])
        supplier = self.suppliers.match(owner_id, invoice["supplier_id"] if invoice else None, row["supplier_name"])
        if supplier is None:
            raise HTTPException(409, "There is no saved supplier to update.")
        self.suppliers.update(owner_id, supplier["supplier_id"], name=supplier["name"], bank_id=row["bank_id"],
                              account_id=row["account_id"], avg_amount_minor=supplier["avg_amount_minor"])
        with session(self.db_path) as db:
            db.execute("UPDATE invoice_payments SET owner_decision = 'resolved' WHERE proposal_id = ?", (proposal_id,))
        self.invoices.set_status(owner_id, row["invoice_id"], "unpaid")
        self.activity.add(
            owner_id, "supplier_account_changed",
            f"You confirmed that {supplier['name']} moved to account {mask(row['account_id'])} "
            f"(was {supplier['masked_account']}). Ask your AI to propose the payment again.", proposal_id,
        )
        return self.view(self._row(owner_id, proposal_id))

    def withdraw_report(self, owner_id: str, proposal_id: str) -> dict:
        """Take back this business's own scam report for the payment's account."""
        row = self._row(owner_id, proposal_id)
        if row is None:
            raise HTTPException(404, "Payment not found.")
        if not self.scam.withdraw(owner_id, row["bank_id"], row["account_id"]):
            raise HTTPException(409, "You have no report on this account.")
        invoice = self.invoices.get(owner_id, row["invoice_id"])
        if invoice and invoice["status"] == "blocked":
            self.invoices.set_status(owner_id, row["invoice_id"], "unpaid")
        self.activity.add(owner_id, "report_withdrawn",
                          f"You withdrew your scam report on account {mask(row['account_id'])}.", proposal_id)
        return self.view(self._row(owner_id, proposal_id))

    # -- one-time approval links (the AI hands the owner a link; only the owner can authorise at the bank) -------
    LINK_LIFETIME_SECONDS = 600

    def create_approval_link(self, owner_id: str, agent_id: str, proposal_id: str) -> str:
        row = self._row(owner_id, proposal_id)  # any proposal of this business: the owner still has to open the link
        if row is None:
            raise HTTPException(404, "Payment not found.")
        status = self.attempts.status_for(proposal_id)
        if status["payment_status"] != "NOT_STARTED" and not is_abandoned(status):
            raise HTTPException(409, "This payment has already been started or paid.")
        if row["decision"] == "BLOCK":
            raise HTTPException(409, "A blocked payment can never be approved.")
        if row["owner_decision"] in ("rejected", "resolved"):
            raise HTTPException(409, "The owner already dealt with this payment.")
        # A held payment gets a link too. Opening it is the owner's decision to release the hold: it is recorded
        # when the link is opened, then the owner still logs in and confirms at the bank. The AI cannot open links.
        releases_hold = row["decision"] == "HOLD" and row["owner_decision"] != "approved"
        token = secrets.token_urlsafe(32)
        with session(self.db_path) as db:
            db.execute(
                "INSERT INTO approval_links (token_hash, owner_id, proposal_id, expires_at, used, releases_hold, created_at)"
                " VALUES (?, ?, ?, ?, 0, ?, ?)",
                (hashlib.sha256(token.encode()).hexdigest(), owner_id, proposal_id,
                 time.time() + self.LINK_LIFETIME_SECONDS, int(releases_hold), now_iso()),
            )
        what = "approve the held payment of" if releases_hold else "approve"
        self.activity.add(owner_id, "approval_link",
                          f"A one-time link to {what} {eur(row['amount_minor'])} to {row['supplier_name']} was created for you.",
                          proposal_id)
        return token

    def release_hold(self, owner_id: str, proposal_id: str) -> None:
        """The owner opened a link made for a held payment: record the approval, with the same checks as the owner app."""
        row = self._row(owner_id, proposal_id)
        if row and row["decision"] == "HOLD" and row["owner_decision"] != "approved":
            self.decide(owner_id, proposal_id, "approve")

    def consume_approval_link(self, token: str) -> tuple[str, str, bool] | None:
        """Single use. Returns (owner_id, proposal_id, releases_hold), or None if unknown, used or expired."""
        digest = hashlib.sha256(token.encode()).hexdigest()
        with session(self.db_path) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM approval_links WHERE token_hash = ?", (digest,)).fetchone()
            if row is None or row["used"] or row["expires_at"] < time.time():
                return None
            db.execute("UPDATE approval_links SET used = 1 WHERE token_hash = ?", (digest,))
        return row["owner_id"], row["proposal_id"], bool(row["releases_hold"])

    # -- bank handoff -----------------------------------------------------------------
    def approvable(self, proposal_id: str, owner_id: str) -> Approvable | None:
        """Gate for start-approval. Re-runs every check; only CLEAR or owner-approved HOLD may reach the bank."""
        row = self._row(owner_id, proposal_id)
        if row is None:
            return None
        def has_conflict(db) -> bool:
            duplicate = self._duplicate(
                db, owner_id, row["supplier_key"], row["supplier_name"], row["invoice_no"], proposal_id,
            )
            return bool(duplicate and duplicate["match"] == "confirmed")

        frozen = Approvable(
            owner_id=owner_id, purchase_id=row["invoice_id"], quote_id=row["invoice_id"], bank_id=row["bank_id"],
            account_id=row["account_id"], amount_minor=row["amount_minor"], currency=row["currency"],
            expires_at=time.time() + APPROVAL_LIFETIME_SECONDS, has_conflict=has_conflict,
        )
        if self.attempts.status_for(proposal_id)["payment_status"] != "NOT_STARTED":
            return frozen  # a repeat call: the attempt row already holds the frozen values
        if row["decision"] == "BLOCK":
            raise HTTPException(409, "This payment is blocked and can never be approved.")
        if row["owner_decision"] == "rejected":
            raise HTTPException(409, "You rejected this payment.")
        if row["decision"] == "HOLD" and row["owner_decision"] != "approved":
            raise HTTPException(409, "This payment needs your approval first.")

        invoice = self.invoices.get(owner_id, row["invoice_id"])
        request = json.loads(row["request_data"])
        facts = InvoiceFacts(
            supplier_name=row["supplier_name"], invoice_no=row["invoice_no"], bank_id=row["bank_id"],
            account_id=row["account_id"], amount_minor=row["amount_minor"], currency=row["currency"],
            hidden_text=row["hidden_text"], proposed_account_id=request["recipient_account_id"],
            proposed_amount_minor=request["amount_minor"], **(self._text_facts(invoice) if invoice else {}),
            has_suspicious_text=bool(invoice and self._has_suspicious_text(invoice)),
        )
        with session(self.db_path) as db:
            decision, reasons, _ = self._classify(
                db, owner_id, row["agent_id"], facts, invoice["supplier_id"] if invoice else None, proposal_id
            )
            # DUPLICATE_INVOICE only reflects another open proposal; a real duplicate becomes a BLOCK.
            seen = {reason["code"] for reason in json.loads(row["reasons"] or "[]")} | {"DUPLICATE_INVOICE"}
            new_hold = decision == "HOLD" and any(reason["code"] not in seen for reason in reasons)
            worse = decision == "BLOCK" or (decision == "HOLD" and (row["decision"] == "CLEAR" or new_hold))
            if worse:
                db.execute(
                    "UPDATE invoice_payments SET decision = ?, reasons = ?, owner_decision = NULL WHERE proposal_id = ?",
                    (decision, json.dumps(reasons), proposal_id),
                )
        if worse:
            if invoice and decision == "BLOCK":
                self.invoices.set_status(owner_id, row["invoice_id"], "blocked")
            self.activity.add(
                owner_id, "recheck",
                f"Checks were repeated before paying {row['supplier_name']} and now say "
                f"{'blocked' if decision == 'BLOCK' else 'needs your decision'}: {reasons[0]['message']}", proposal_id,
            )
            raise HTTPException(
                409, "Something changed since this was checked: " + reasons[0]["message"]
            )
        return frozen

    def on_payment_result(self, owner_id: str, proposal_id: str) -> None:
        row = self._row(owner_id, proposal_id)
        if row is None:
            return
        status = self.attempts.status_for(proposal_id)
        invoice = self.invoices.get(owner_id, row["invoice_id"])
        if status["payment_status"] == "COMPLETED":
            self.invoices.set_status(owner_id, row["invoice_id"], "paid")
            self.activity.add(
                owner_id, "payment_completed",
                f"Paid {eur(row['amount_minor'])} to {row['supplier_name']}. Bank reference {status.get('bank_reference', '')}.",
                proposal_id,
            )
        elif status["payment_status"] == "FAILED":
            if invoice and invoice["status"] == "proposed":
                self.invoices.set_status(owner_id, row["invoice_id"], "unpaid")
            self.activity.add(
                owner_id, "payment_failed",
                f"The bank payment of {eur(row['amount_minor'])} to {row['supplier_name']} did not go through "
                f"({status.get('failure_code', 'FAILED')}). Nothing was paid.", proposal_id,
            )
        elif status["payment_status"] == "NEEDS_RECONCILIATION":
            self.activity.add(
                owner_id, "payment_uncertain",
                f"The bank did not confirm the payment to {row['supplier_name']}. Do not pay again until it is checked.",
                proposal_id,
            )
