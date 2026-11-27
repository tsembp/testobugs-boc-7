from dataclasses import dataclass


@dataclass(frozen=True)
class Approvable:
    """The frozen transfer that start-approval hands to the bank client."""

    owner_id: str
    purchase_id: str
    quote_id: str
    bank_id: str
    account_id: str
    amount_minor: int
    currency: str
    expires_at: float  # epoch seconds
