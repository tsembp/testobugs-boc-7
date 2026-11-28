"""Shared scam list across businesses. Accounts are stored only as keyed hashes, and reports never say who made them."""

import hashlib
import hmac
import os
import secrets
from dataclasses import dataclass
from pathlib import Path

from gateway.db import now_iso, session

CONFIRMED_AT = 2  # distinct businesses needed to confirm a scam account


@dataclass(frozen=True)
class ScamStatus:
    businesses: int = 0   # distinct businesses that reported the account
    by_owner: bool = False  # the asking business is one of them


def load_flag_secret(db_path: Path | str) -> bytes:
    """ENTOLI_FLAG_SECRET, else a random secret kept next to the database so hashes survive restarts."""
    env = os.getenv("ENTOLI_FLAG_SECRET")
    if env:
        return env.encode()
    path = Path(db_path).with_name("flag_secret")
    if not path.exists():
        path.write_text(secrets.token_hex(32))
        path.chmod(0o600)
    return path.read_text().strip().encode()


class ScamList:
    def __init__(self, db_path: Path | str, secret: bytes) -> None:
        self.db_path = db_path
        self.secret = secret

    def account_hash(self, bank_id: str, account_id: str) -> str:
        # Case and spacing are ignored here so a re-typed account still matches the shared list.
        bank, account = ("".join(value.split()).upper() for value in (bank_id, account_id))
        return hmac.new(self.secret, f"{bank}:{account}".encode(), hashlib.sha256).hexdigest()

    def status(self, owner_id: str, bank_id: str, account_id: str) -> ScamStatus:
        with session(self.db_path) as db:
            owners = {
                row["owner_id"]
                for row in db.execute(
                    "SELECT owner_id FROM scam_reports WHERE account_hash = ?", (self.account_hash(bank_id, account_id),)
                )
            }
        return ScamStatus(len(owners), owner_id in owners)

    def withdraw(self, owner_id: str, bank_id: str, account_id: str) -> bool:
        """Remove this business's own report. Returns True if there was one."""
        with session(self.db_path) as db:
            cursor = db.execute(
                "DELETE FROM scam_reports WHERE account_hash = ? AND owner_id = ?",
                (self.account_hash(bank_id, account_id), owner_id),
            )
        return cursor.rowcount == 1

    def report(self, owner_id: str, bank_id: str, account_id: str, reason: str) -> bool:
        """Returns True if this business had not reported the account before."""
        with session(self.db_path) as db:
            cursor = db.execute(
                "INSERT OR IGNORE INTO scam_reports (account_hash, owner_id, reason, created_at) VALUES (?, ?, ?, ?)",
                (self.account_hash(bank_id, account_id), owner_id, reason, now_iso()),
            )
        return cursor.rowcount == 1
