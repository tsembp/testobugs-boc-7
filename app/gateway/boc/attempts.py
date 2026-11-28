import sqlite3
import time
from collections.abc import Callable
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path

ACTIVE_SQL = "'INITIATING', 'AWAITING_BANK_APPROVAL', 'EXECUTING', 'COMPLETED', 'NEEDS_RECONCILIATION'"
# Both reservation indexes and reads must treat uncertain and completed payments alike.


# An approval the person walked away from can be started again: nothing was executed, so no money moved.
# Anything further along (executing, completed, uncertain) never restarts.
RESTARTABLE_FAILURES = ("APPROVAL_EXPIRED", "APPROVAL_CANCELLED", "BANK_BAD_STATE")


def is_abandoned(status: dict) -> bool:
    """`status` is an attempt's public status. True when the bank approval was never finished."""
    return status["payment_status"] == "AWAITING_BANK_APPROVAL" or (
        status["payment_status"] == "FAILED" and status.get("failure_code") in RESTARTABLE_FAILURES)


@dataclass(frozen=True)
class Attempt:
    proposal_id: str
    owner_id: str
    browser_hash: str
    payment_status: str
    bank_payment_id: str | None
    bank_reference: str | None
    bank_result_code: str | None

    def public_status(self) -> dict[str, str]:
        result = {"payment_status": self.payment_status}
        if self.bank_reference:
            result["bank_reference"] = self.bank_reference
        if self.payment_status == "FAILED" and self.bank_result_code:
            result["failure_code"] = self.bank_result_code
        return result


class AttemptConflict(Exception):
    pass


class AttemptRepository:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        with self._connection() as db:
            db.executescript(f"""
                CREATE TABLE IF NOT EXISTS bank_attempts (
                    proposal_id TEXT PRIMARY KEY,
                    owner_id TEXT NOT NULL,
                    purchase_id TEXT NOT NULL,
                    quote_id TEXT NOT NULL,
                    recipient_bank_id TEXT NOT NULL,
                    recipient_account_id TEXT NOT NULL,
                    amount_minor INTEGER NOT NULL,
                    currency TEXT NOT NULL,
                    reference TEXT NOT NULL,
                    browser_hash TEXT NOT NULL,
                    state_hash TEXT NOT NULL UNIQUE,
                    approval_expires_at REAL NOT NULL,
                    payment_status TEXT NOT NULL,
                    bank_payment_id TEXT UNIQUE,
                    bank_reference TEXT,
                    bank_result_code TEXT
                );
                CREATE UNIQUE INDEX IF NOT EXISTS bank_attempt_unique_purchase
                    ON bank_attempts (owner_id, purchase_id)
                    WHERE payment_status IN ({ACTIVE_SQL});
                CREATE UNIQUE INDEX IF NOT EXISTS bank_attempt_unique_quote
                    ON bank_attempts (owner_id, quote_id)
                    WHERE payment_status IN ({ACTIVE_SQL});
            """)

    @contextmanager
    def _connection(self):
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.row_factory = sqlite3.Row
            yield db

    @staticmethod
    def _find(db, where: str, parameters: tuple) -> Attempt | None:
        row = db.execute(
            "SELECT proposal_id, owner_id, browser_hash, payment_status, bank_payment_id, "
            f"bank_reference, bank_result_code FROM bank_attempts WHERE {where}",
            parameters,
        ).fetchone()
        return Attempt(**dict(row)) if row else None

    def status_for(self, proposal_id: str) -> dict:
        with self._connection() as db:
            attempt = self._find(db, "proposal_id = ?", (proposal_id,))
        return attempt.public_status() if attempt else {"payment_status": "NOT_STARTED"}

    def has_conflict(self, owner_id: str, purchase_id: str, quote_id: str) -> bool:
        with self._connection() as db:
            return db.execute(
                f"""
                SELECT 1 FROM bank_attempts
                WHERE owner_id = ? AND (purchase_id = ? OR quote_id = ?)
                AND payment_status IN ({ACTIVE_SQL})
                AND (payment_status != 'AWAITING_BANK_APPROVAL' OR approval_expires_at > ?)
                LIMIT 1
                """,
                (owner_id, purchase_id, quote_id, time.time()),
            ).fetchone() is not None

    def reserve(
        self, *, proposal_id: str, owner_id: str, purchase_id: str, quote_id: str,
        bank_id: str, account_id: str, amount_minor: int, currency: str, reference: str,
        browser_hash: str, state_hash: str, expires_at: float,
        has_conflict: Callable[[sqlite3.Connection], bool] | None = None,
    ) -> Attempt | None:
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                """
                UPDATE bank_attempts SET payment_status = 'FAILED', bank_result_code = 'APPROVAL_EXPIRED'
                WHERE owner_id = ? AND (purchase_id = ? OR quote_id = ?)
                AND payment_status = 'AWAITING_BANK_APPROVAL' AND approval_expires_at <= ?
                """,
                (owner_id, purchase_id, quote_id, time.time()),
            )
            existing = self._find(db, "proposal_id = ?", (proposal_id,))
            if existing:
                return existing
            if has_conflict and has_conflict(db):
                raise AttemptConflict
            try:
                db.execute(
                    """
                    INSERT INTO bank_attempts (
                        proposal_id, owner_id, purchase_id, quote_id, recipient_bank_id,
                        recipient_account_id, amount_minor, currency, reference, browser_hash,
                        state_hash, approval_expires_at, payment_status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'INITIATING')
                    """,
                    (proposal_id, owner_id, purchase_id, quote_id, bank_id, account_id,
                     amount_minor, currency, reference, browser_hash, state_hash, expires_at),
                )
            except sqlite3.IntegrityError:
                raise AttemptConflict from None
            return None

    def restart(self, *, proposal_id: str, browser_hash: str, state_hash: str, expires_at: float) -> bool:
        """Take over an abandoned attempt for a new bank approval, unless the same browser can simply carry on with the
        bank request it already has (the caller reopens that). The old bank request is never executed: it needs our
        call with a code, and the old state no longer matches."""
        failures = ", ".join(f"'{code}'" for code in RESTARTABLE_FAILURES)
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            cursor = db.execute(
                f"""
                UPDATE bank_attempts
                SET browser_hash = ?, state_hash = ?, approval_expires_at = ?, payment_status = 'INITIATING',
                    bank_payment_id = NULL, bank_reference = NULL, bank_result_code = NULL
                WHERE proposal_id = ? AND (payment_status = 'AWAITING_BANK_APPROVAL'
                    OR (payment_status = 'FAILED' AND bank_result_code IN ({failures})))
                  AND NOT (payment_status = 'AWAITING_BANK_APPROVAL' AND browser_hash = ? AND approval_expires_at > ?)
                """,
                (browser_hash, state_hash, expires_at, proposal_id, browser_hash, time.time()),
            )
            return cursor.rowcount == 1

    def awaiting_approval(self, proposal_id: str, payment_id: str) -> None:
        with self._connection() as db:
            db.execute(
                """
                UPDATE bank_attempts SET payment_status = 'AWAITING_BANK_APPROVAL', bank_payment_id = ?
                WHERE proposal_id = ? AND payment_status = 'INITIATING'
                """,
                (payment_id, proposal_id),
            )

    def claim_callback(
        self, *, state_hash: str, browser_hash: str, failure_code: str | None,
    ) -> tuple[Attempt | None, bool]:
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            key = (state_hash, browser_hash)
            attempt = self._find(db, "state_hash = ? AND browser_hash = ?", key)
            if attempt is None or attempt.payment_status != "AWAITING_BANK_APPROVAL":
                return attempt, False
            expiry = db.execute(
                "SELECT approval_expires_at FROM bank_attempts WHERE proposal_id = ?",
                (attempt.proposal_id,),
            ).fetchone()[0]
            if failure_code or expiry <= time.time():
                code = failure_code or "APPROVAL_EXPIRED"
                db.execute(
                    "UPDATE bank_attempts SET payment_status = 'FAILED', bank_result_code = ? "
                    "WHERE proposal_id = ?",
                    (code, attempt.proposal_id),
                )
                return attempt, False
            db.execute(
                "UPDATE bank_attempts SET payment_status = 'EXECUTING' WHERE proposal_id = ?",
                (attempt.proposal_id,),
            )
            return attempt, True

    def finish(
        self, proposal_id: str, *, previous_status: str, status: str,
        bank_reference: str | None = None, result_code: str | None = None,
    ) -> None:
        with self._connection() as db:
            db.execute(
                """
                UPDATE bank_attempts
                SET payment_status = ?, bank_reference = ?, bank_result_code = ?
                WHERE proposal_id = ? AND payment_status = ?
                """,
                (status, bank_reference, result_code, proposal_id, previous_status),
            )

    def browser_attempt(self, proposal_id: str, browser_hash: str) -> "Attempt | None":
        with self._connection() as db:
            return self._find(db, "proposal_id = ? AND browser_hash = ?", (proposal_id, browser_hash))

    def browser_result(self, proposal_id: str, browser_hash: str) -> dict | None:
        with self._connection() as db:
            attempt = self._find(db, "proposal_id = ? AND browser_hash = ?", (proposal_id, browser_hash))
        if attempt is None:
            return None
        return {"proposal_id": attempt.proposal_id, **attempt.public_status()}
