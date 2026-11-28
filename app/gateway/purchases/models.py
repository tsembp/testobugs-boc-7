from datetime import date, datetime
from enum import StrEnum
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator


def https_origin(value: str) -> str:
    """`https://host[:port]` and nothing more, lower-cased, so two spellings of one site compare equal."""
    parts = urlsplit(value.strip())
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        raise ValueError("must be an https origin such as https://shop.example")
    if parts.path not in ("", "/") or parts.query or parts.fragment:
        raise ValueError("must be an origin only: no path, query or fragment")
    port = f":{parts.port}" if parts.port not in (None, 443) else ""
    return f"https://{parts.hostname.lower()}{port}"


def https_host(value: str) -> str:
    """The host (and port) of an https URL, for comparing a page with a site."""
    parts = urlsplit(value.strip())
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        raise ValueError("must be an https URL")
    return f"{parts.hostname.lower()}{f':{parts.port}' if parts.port not in (None, 443) else ''}"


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


class NavigationStep(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    url: str = Field(min_length=1, max_length=500)


class Evidence(BaseModel):
    """What the agent says it did. Advisory only: it can add a Hold reason, never remove one."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    navigation: list[NavigationStep] = Field(default_factory=list, max_length=20)


class ProposalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    intent_id: str = Field(min_length=1, max_length=80)
    quote_id: str = Field(min_length=1, max_length=80)
    # Claims about the site the agent booked on. Entoli compares them with its own quote store.
    merchant_origin: str = Field(max_length=300)
    checkout_url: str = Field(max_length=500)
    proposed_payment: ProposedPayment
    evidence: Evidence | None = None

    @field_validator("merchant_origin")
    @classmethod
    def _origin(cls, value: str) -> str:
        return https_origin(value)

    @field_validator("checkout_url")
    @classmethod
    def _checkout(cls, value: str) -> str:
        https_host(value)  # raises unless it is an https URL
        return value.strip()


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
    origin: str | None = None  # the merchant's registered site; None means Entoli has no record of it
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
    merchant_origin: str | None = None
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
