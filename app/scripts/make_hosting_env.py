"""Write the settings for a hosted copy of Entoli into private files. Secret values are never printed.

From app/:  python -m scripts.make_hosting_env --host https://your-service.onrender.com [--with-bank]

Creates (mode 600, outside the repo):  ~/entoli-hosting/settings.env   paste into the host's environment settings
                                       ~/entoli-hosting/notes.txt      the tokens you need yourself
"""

import argparse
import json
import os
import re
import secrets
from pathlib import Path

REPO_ENV = Path(__file__).resolve().parents[2] / ".env"
BANK_NAMES = ("boc_sandbox_client_id", "boc_sandbox_secret", "BOC_SANDBOX_DEBTOR_ACCOUNT_ID",
              "ENTOLI_DEMO_SUPPLIER_ACCOUNT_IDS")


def read_env(path: Path) -> dict[str, str]:
    values = {}
    for line in path.read_text().splitlines():
        match = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)=(.*)$", line)
        if match:
            values[match.group(1)] = match.group(2).strip().strip("'\"")
    return values


def write_private(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as handle:
        handle.write(text)
    path.chmod(0o600)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--host", required=True, help="the public address of the hosted copy, https://...")
    parser.add_argument("--with-bank", action="store_true", help="also include the BoC sandbox settings from the repo .env")
    parser.add_argument("--bank-source", default=str(REPO_ENV), help="where the BoC settings are read from")
    parser.add_argument("--out", default=str(Path.home() / "entoli-hosting"))
    args = parser.parse_args(argv)
    host = args.host.rstrip("/")
    if not host.startswith("https://"):
        parser.error("--host must start with https://")

    owners = {"maria": secrets.token_urlsafe(32), "nikos": secrets.token_urlsafe(32)}
    connectors = {name: "eag_" + secrets.token_urlsafe(32) for name in owners}
    settings = {
        "ENTOLI_OWNER_TOKENS": json.dumps({token: name for name, token in owners.items()}),
        "ENTOLI_PROVISIONED_AGENTS": json.dumps({token: name for name, token in connectors.items()}),
        "ENTOLI_SEED_DEMO": "1",
        "ENTOLI_PUBLIC_URL": host,
    }
    if args.with_bank:
        source = read_env(Path(args.bank_source))
        missing = [name for name in BANK_NAMES if not source.get(name)]
        if missing:
            parser.error("missing in the bank source: " + ", ".join(missing))
        settings.update({name: source[name] for name in BANK_NAMES})
        settings["BOC_REDIRECT_URI"] = f"{host}/v1/bank/callback"

    out = Path(args.out)
    write_private(out / "settings.env", "".join(f"{k}={v}\n" for k, v in settings.items()))
    write_private(out / "notes.txt", "\n".join([
        "Entoli hosted copy: keep this file private.", "",
        f"Open:                    {host}",
        f"Sign in as Maria's Café: paste  {owners['maria']}",
        f"Sign in as Nikos's Bakery: paste  {owners['nikos']}", "",
        "claude.ai connector for Maria (add once):", f"  {host}/mcp/t/{connectors['maria']}",
        "claude.ai connector for Nikos (optional, a second connector):", f"  {host}/mcp/t/{connectors['nikos']}", "",
        *(["The bank step is on. Also add this redirect URL in the BoC sandbox portal (My apps, Edit app, OAuth Redirect URL):",
           f"  {host}/v1/bank/callback", ""] if args.with_bank else ["The bank step is off (no BoC settings included).", ""]),
    ]))
    print(f"Wrote {out / 'settings.env'} and {out / 'notes.txt'} (mode 600).")
    print("Settings included:", ", ".join(settings))
    print("Paste settings.env into the host's environment settings. Open notes.txt for your sign-in tokens and connector URLs.")


if __name__ == "__main__":
    main()
