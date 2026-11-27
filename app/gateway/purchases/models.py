from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, StrictInt


class Recipient(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    bank_id: str = Field(min_length=1, max_length=40)
    account_id: str = Field(min_length=1, max_length=80)

    def masked_account(self) -> str:
        return "••••" + (self.account_id[-4:] if len(self.account_id) > 4 else "")


class ProposedPayment(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    recipient: Recipient
    # Bound amounts to SQLite’s signed integer range while allowing nonpositive values into the classifier.
    amount_minor: StrictInt = Field(ge=-(2**63), lt=2**63)
    currency: str = Field(pattern=r"^[A-Z]{3}$")


class ProposalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    intent_id: str = Field(min_length=1, max_length=80)
    quote_id: str = Field(min_length=1, max_length=80)
    proposed_payment: ProposedPayment


class Booking(BaseModel):
    property_id: str
    check_in: date
    check_out: date
    guest_count: int


class Intent(BaseModel):
    intent_id: str
    purchase_id: str
    owner_id: str
    booking: Booking
    currency: str
    maximum_minor: int


class Quote(BaseModel):
    quote_id: str
    owner_id: str
    purchase_id: str
    merchant_name: str
    booking: Booking
    amount_minor: int
    currency: str
    recipient: Recipient
    expires_at: datetime


class Decision(StrEnum):
    CLEAR = "CLEAR"
    HOLD = "HOLD"
    BLOCK = "BLOCK"


class Reason(BaseModel):
    code: str
    message: str


class ReviewSummary(Booking):
    merchant_name: str | None
    amount_minor: int
    currency: str
    masked_recipient: str | None
    masked_proposed_recipient: str


class StoredProposal(BaseModel):
    proposal_id: str
    owner_id: str
    agent_id: str
    purchase_id: str
    quote_id: str
    decision: Decision
    reasons: list[Reason]
    checked_recipient: Recipient | None
    amount_minor: int
    currency: str
    quote_expires_at: datetime | None
    review: ReviewSummary
    created_at: datetime

    def public_response(self) -> dict[str, object]:
        return {
            "proposal_id": self.proposal_id,
            "decision": self.decision.value,
            "reasons": [reason.model_dump() for reason in self.reasons],
            "payment_status": "NOT_STARTED",
            "review": self.review.model_dump(mode="json"),
        }
