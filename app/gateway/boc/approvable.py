from collections.abc import Callable
from dataclasses import dataclass
from sqlite3 import Connection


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
    has_conflict: Callable[[Connection], bool] | None = None
