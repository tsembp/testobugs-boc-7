"""SQLite access and the Invoice Guard schema. Legacy hotel tables live in their own modules."""

import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS owners (
    owner_id TEXT PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS agents (
    agent_id TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL,
    name TEXT NOT NULL,
    token_hash TEXT NOT NULL UNIQUE,
    active INTEGER NOT NULL DEFAULT 1,
    max_payment_minor INTEGER,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS suppliers (
    owner_id TEXT NOT NULL,
    supplier_id TEXT NOT NULL,
    name TEXT NOT NULL,
    bank_id TEXT NOT NULL,
    account_id TEXT NOT NULL,
    avg_amount_minor INTEGER,
    created_at TEXT NOT NULL,
    PRIMARY KEY (owner_id, supplier_id)
);
CREATE TABLE IF NOT EXISTS invoices (
    owner_id TEXT NOT NULL,
    invoice_id TEXT NOT NULL,
    supplier_id TEXT,
    supplier_name TEXT NOT NULL,
    invoice_no TEXT NOT NULL,
    bank_id TEXT NOT NULL,
    account_id TEXT NOT NULL,
    amount_minor INTEGER NOT NULL,
    currency TEXT NOT NULL,
    pdf_path TEXT,
    visible_text TEXT NOT NULL DEFAULT '',
    hidden_text TEXT NOT NULL DEFAULT '',
    faint_text TEXT NOT NULL DEFAULT '',
    flags TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'unpaid',
    created_at TEXT NOT NULL,
    PRIMARY KEY (owner_id, invoice_id)
);
CREATE TABLE IF NOT EXISTS scam_reports (
    account_hash TEXT NOT NULL,
    owner_id TEXT NOT NULL,
    reason TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (account_hash, owner_id)
);
CREATE TABLE IF NOT EXISTS invoice_payments (
    proposal_id TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL,
    agent_id TEXT NOT NULL,
    invoice_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    request_data TEXT NOT NULL,
    decision TEXT NOT NULL,
    reasons TEXT NOT NULL,
    supplier_key TEXT NOT NULL,
    supplier_name TEXT NOT NULL,
    invoice_no TEXT NOT NULL,
    bank_id TEXT NOT NULL,
    account_id TEXT NOT NULL,
    amount_minor INTEGER NOT NULL,
    currency TEXT NOT NULL,
    hidden_text TEXT NOT NULL DEFAULT '',
    owner_decision TEXT,
    created_at TEXT NOT NULL,
    UNIQUE (owner_id, agent_id, idempotency_key)
);
CREATE TABLE IF NOT EXISTS approval_links (
    token_hash TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL,
    proposal_id TEXT NOT NULL,
    expires_at REAL NOT NULL,
    used INTEGER NOT NULL DEFAULT 0,
    releases_hold INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id TEXT NOT NULL,
    at TEXT NOT NULL,
    kind TEXT NOT NULL,
    summary TEXT NOT NULL,
    proposal_id TEXT
);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def session(db_path: Path | str):
    """One connection per call; commits on success, rolls back on error."""
    with closing(sqlite3.connect(db_path, timeout=10)) as connection, connection:
        connection.row_factory = sqlite3.Row
        yield connection


def init_schema(db_path: Path | str) -> None:
    with session(db_path) as db:
        db.executescript(SCHEMA)
        have = {row["name"] for row in db.execute("PRAGMA table_info(invoices)")}
        for column in ("faint_text", "flags"):  # databases made before these columns existed
            if column not in have:
                db.execute(f"ALTER TABLE invoices ADD COLUMN {column} TEXT NOT NULL DEFAULT ''")
        links = {row["name"] for row in db.execute("PRAGMA table_info(approval_links)")}
        if "releases_hold" not in links:  # databases made before holds could be approved from a link
            db.execute("ALTER TABLE approval_links ADD COLUMN releases_hold INTEGER NOT NULL DEFAULT 0")
