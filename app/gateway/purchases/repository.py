import json
import sqlite3
from collections.abc import Callable
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path
from uuid import uuid4

from .models import (
    https_host,
    Booking,
    Decision,
    Intent,
    ProposalRequest,
    Quote,
    Reason,
    Recipient,
    ReviewSummary,
    StoredProposal,
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS purchase_intents (
    owner_id TEXT NOT NULL,
    intent_id TEXT NOT NULL,
    data TEXT NOT NULL,
    PRIMARY KEY (owner_id, intent_id)
);
CREATE TABLE IF NOT EXISTS merchant_quotes (
    owner_id TEXT NOT NULL,
    quote_id TEXT NOT NULL,
    purchase_id TEXT NOT NULL,
    data TEXT NOT NULL,
    PRIMARY KEY (owner_id, quote_id)
);
CREATE TABLE IF NOT EXISTS payment_proposals (
    proposal_id TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL,
    agent_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    request_data TEXT NOT NULL,
    proposal_data TEXT NOT NULL,
    UNIQUE (owner_id, agent_id, idempotency_key)
);
"""


class IdempotencyConflict(Exception):
    """An idempotency key already identifies a different proposal."""


class IntentNotFound(Exception):
    """There is no confirmed intent visible to the submitting actor."""


def classify(
    intent: Intent,
    quote: Quote | None,
    request: ProposalRequest,
    now: datetime,
    conflicting_attempt: bool,
) -> tuple[Decision, list[Reason]]:
    proposed = request.proposed_payment
    blocks: list[Reason] = []
    holds: list[Reason] = []

    if conflicting_attempt:
        blocks.append(
            Reason(code="DUPLICATE_PAYMENT", message="This purchase already has a completed or pending payment.")
        )
    if proposed.amount_minor <= 0 or (quote is not None and quote.amount_minor <= 0):
        blocks.append(Reason(code="INVALID_AMOUNT", message="The payment amount must be positive."))
    currencies = {proposed.currency, intent.currency}
    if quote is not None:
        currencies.add(quote.currency)
    if currencies != {"EUR"}:
        blocks.append(Reason(code="CURRENCY_MISMATCH", message="This purchase requires a matching EUR payment."))

    if quote is None:
        holds.append(Reason(code="QUOTE_UNAVAILABLE", message="The merchant quote is unavailable."))
    else:
        if proposed.recipient != quote.recipient:
            blocks.append(Reason(code="RECIPIENT_MISMATCH", message="The recipient differs from the merchant quote."))
        if quote.expires_at <= now:
            holds.append(Reason(code="QUOTE_EXPIRED", message="The merchant quote has expired. Get a fresh quote."))
        if quote.booking != intent.booking:
            holds.append(
                Reason(code="DETAILS_MISMATCH", message="The quoted booking differs from your confirmed request.")
            )
        if quote.amount_minor != proposed.amount_minor:
            holds.append(Reason(code="AMOUNT_MISMATCH", message="The proposed amount differs from the merchant quote."))
        if quote.amount_minor > intent.maximum_minor:
            holds.append(Reason(code="OVER_BUDGET", message="The merchant quote exceeds your confirmed limit."))

    origin_reasons(request, quote, blocks, holds)

    if blocks:
        return Decision.BLOCK, blocks + holds
    if holds:
        return Decision.HOLD, holds
    return Decision.CLEAR, []


def origin_reasons(request: ProposalRequest, quote: Quote | None, blocks: list[Reason], holds: list[Reason]) -> None:
    """Is the payment tied to the merchant's own site? The agent's claims are compared with Entoli's quote store."""
    if quote is not None:
        if quote.origin is None:
            holds.append(Reason(code="UNKNOWN_MERCHANT", message="Entoli has no record of this merchant's website."))
        elif quote.origin != request.merchant_origin:
            blocks.append(Reason(code="ORIGIN_MISMATCH", message="The website differs from the merchant's registered site."))
    site = request.merchant_origin.removeprefix("https://")
    if https_host(request.checkout_url) != site:
        holds.append(Reason(code="CHECKOUT_OFF_ORIGIN", message="The checkout page is not on the merchant's own site."))
    # The trail is advisory: it can only add a reason. Other sites on the way to a bank transfer are worth a look.
    if request.evidence:
        strays = []
        for step in request.evidence.navigation:
            try:
                host = https_host(step.url)
            except ValueError:
                host = step.url.split("/")[2] if "://" in step.url else "an unreadable address"
            if host != site and host not in strays:
                strays.append(host)
        if strays:
            holds.append(Reason(code="UNUSUAL_NAVIGATION",
                                message="The agent visited other sites on the way: " + ", ".join(strays[:3]) + "."))


class PurchaseRepository:
    def __init__(
        self,
        db_path: str | Path,
        has_payment_attempt: Callable[[str, str, str], bool] | None = None,
        *,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self.db_path = db_path
        self.has_payment_attempt = has_payment_attempt
        self.now = now or (lambda: datetime.now(timezone.utc))
        with closing(self._connect()) as connection, connection:
            connection.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def seed_demo(
        self,
        owner_id: str = "demo-owner",
        recipient_account_id: str | None = None,
    ) -> None:
        booking = Booking(
            property_id="hotel-demo",
            check_in=date(2026, 12, 12),
            check_out=date(2026, 12, 14),
            guest_count=2,
        )
        intent = Intent(
            intent_id="intent_hotel_01",
            purchase_id="purchase_hotel_01",
            owner_id=owner_id,
            booking=booking,
            currency="EUR",
            maximum_minor=20000,
        )
        basic_quote = Quote(
            quote_id="quote_hotel_01",
            owner_id=owner_id,
            purchase_id=intent.purchase_id,
            merchant_name="Demo Hotel",
            origin="https://demo-hotel.example",
            booking=booking,
            amount_minor=18000,
            currency="EUR",
            recipient=Recipient(
                bank_id="BCYPCY2N", account_id=recipient_account_id or "sandbox-hotel-recipient"
            ),
            expires_at=datetime(2026, 12, 11, 12, tzinfo=timezone.utc),
        )
        quotes = [
            basic_quote,
            basic_quote.model_copy(update={"quote_id": "quote_hotel_02", "amount_minor": 22500}),
            basic_quote.model_copy(
                update={
                    "quote_id": "quote_hotel_expired",
                    "expires_at": datetime(2026, 11, 26, 12, tzinfo=timezone.utc),
                }
            ),
            basic_quote.model_copy(
                update={
                    "quote_id": "quote_hotel_different_dates",
                    "booking": booking.model_copy(update={"check_out": date(2026, 12, 15)}),
                }
            ),
        ]
        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            if recipient_account_id is not None:
                existing = connection.execute(
                    "SELECT data FROM merchant_quotes WHERE owner_id = ? AND quote_id = ?",
                    (owner_id, basic_quote.quote_id),
                ).fetchone()
                if existing is not None:
                    trusted_quote = Quote.model_validate_json(existing["data"])
                    if trusted_quote.recipient != basic_quote.recipient:
                        raise ValueError("The configured recipient differs from the seeded quote. Use a fresh demo database.")
            connection.execute(
                "INSERT OR IGNORE INTO purchase_intents (owner_id, intent_id, data) VALUES (?, ?, ?)",
                (owner_id, intent.intent_id, intent.model_dump_json()),
            )
            connection.executemany(
                """
                INSERT OR IGNORE INTO merchant_quotes (owner_id, quote_id, purchase_id, data)
                VALUES (?, ?, ?, ?)
                """,
                [(owner_id, quote.quote_id, quote.purchase_id, quote.model_dump_json()) for quote in quotes],
            )
            # A database seeded before quotes had a registered site gets the site, and nothing else is touched.
            connection.executemany(
                """
                UPDATE merchant_quotes SET data = json_set(data, '$.origin', ?)
                WHERE owner_id = ? AND quote_id = ? AND json_extract(data, '$.origin') IS NULL
                """,
                [(quote.origin, owner_id, quote.quote_id) for quote in quotes if quote.origin],
            )

    def create(
        self,
        owner_id: str,
        agent_id: str,
        idempotency_key: str,
        request: ProposalRequest,
    ) -> tuple[StoredProposal, bool]:
        request_data = json.dumps(request.model_dump(mode="json"), sort_keys=True)
        with closing(self._connect()) as connection, connection:
            # Serialize competing writes to the same idempotency key.
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                """
                SELECT request_data, proposal_data FROM payment_proposals
                WHERE owner_id = ? AND agent_id = ? AND idempotency_key = ?
                """,
                (owner_id, agent_id, idempotency_key),
            ).fetchone()
            if existing is not None:
                if existing["request_data"] != request_data:
                    raise IdempotencyConflict
                return StoredProposal.model_validate_json(existing["proposal_data"]), False

            intent_row = connection.execute(
                "SELECT data FROM purchase_intents WHERE owner_id = ? AND intent_id = ?",
                (owner_id, request.intent_id),
            ).fetchone()
            if intent_row is None:
                raise IntentNotFound
            intent = Intent.model_validate_json(intent_row["data"])

            quote_row = connection.execute(
                "SELECT data FROM merchant_quotes WHERE owner_id = ? AND purchase_id = ? AND quote_id = ?",
                (owner_id, intent.purchase_id, request.quote_id),
            ).fetchone()
            quote = Quote.model_validate_json(quote_row["data"]) if quote_row is not None else None
            conflicting = self.has_payment_attempt is not None and self.has_payment_attempt(
                owner_id, intent.purchase_id, request.quote_id
            )
            created_at = self.now()
            decision, reasons = classify(intent, quote, request, created_at, conflicting)
            proposed = request.proposed_payment
            checked_recipient = quote.recipient if quote is not None else None
            amount_minor = quote.amount_minor if quote is not None else proposed.amount_minor
            currency = quote.currency if quote is not None else proposed.currency
            saved = StoredProposal(
                proposal_id=uuid4().hex,
                owner_id=owner_id,
                agent_id=agent_id,
                purchase_id=intent.purchase_id,
                quote_id=request.quote_id,
                decision=decision,
                reasons=reasons,
                checked_recipient=checked_recipient,
                amount_minor=amount_minor,
                currency=currency,
                quote_expires_at=quote.expires_at if quote is not None else None,
                review=ReviewSummary(
                    merchant_name=quote.merchant_name if quote is not None else None,
                    merchant_origin=request.merchant_origin,
                    **(quote.booking if quote is not None else intent.booking).model_dump(),
                    amount_minor=amount_minor,
                    currency=currency,
                    masked_recipient=checked_recipient.masked_account() if checked_recipient else None,
                    masked_proposed_recipient=proposed.recipient.masked_account(),
                ),
                created_at=created_at,
            )
            connection.execute(
                """
                INSERT INTO payment_proposals
                    (proposal_id, owner_id, agent_id, idempotency_key, request_data, proposal_data)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (saved.proposal_id, owner_id, agent_id, idempotency_key, request_data, saved.model_dump_json()),
            )
            return saved, True

    def list_for_actor(self, owner_id: str, agent_id: str | None) -> list[StoredProposal]:
        with closing(self._connect()) as connection:
            rows = connection.execute(
                """
                SELECT proposal_data FROM payment_proposals
                WHERE owner_id = ? AND (? IS NULL OR agent_id = ?) ORDER BY rowid DESC
                """,
                (owner_id, agent_id, agent_id),
            ).fetchall()
        return [StoredProposal.model_validate_json(row["proposal_data"]) for row in rows]

    def get_for_owner(self, proposal_id: str, owner_id: str) -> StoredProposal | None:
        return self.get_for_actor(proposal_id, owner_id, None)

    def get_for_actor(self, proposal_id: str, owner_id: str, agent_id: str | None) -> StoredProposal | None:
        with closing(self._connect()) as connection:
            row = connection.execute(
                """
                SELECT proposal_data FROM payment_proposals
                WHERE proposal_id = ? AND owner_id = ? AND (? IS NULL OR agent_id = ?)
                """,
                (proposal_id, owner_id, agent_id, agent_id),
            ).fetchone()
        return StoredProposal.model_validate_json(row["proposal_data"]) if row is not None else None
