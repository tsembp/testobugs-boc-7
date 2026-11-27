def mask(account_id: str) -> str:
    """Show only the last four characters, e.g. ****4521."""
    return "****" + account_id.strip()[-4:]


def eur(minor: int) -> str:
    units, cents = divmod(abs(minor), 100)
    text = f"€{units:,}" if cents == 0 else f"€{units:,}.{cents:02d}"
    return "-" + text if minor < 0 else text


def normalize_account(bank_id: str, account_id: str) -> tuple[str, str]:
    """For storage and exact comparison. Account IDs keep their case: the bank may treat them as case-sensitive."""
    return bank_id.strip().upper(), account_id.strip()
