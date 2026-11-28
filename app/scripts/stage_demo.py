"""Put the demo screen into its starting state through the API. It changes nothing else and deletes nothing.

From app/ (the app must be running):
    python -m scripts.stage_demo                     # local app with ENTOLI_DEMO_LOGIN=1
    python -m scripts.stage_demo --base https://... --owner-token <token>

Maria gets her five ordinary invoices proposed by a staging AI: four come back Ready and the unusual one is held.
The fake invoice CB-2026-119 is left alone, so your live prompt is the first time it is proposed.
Safe to run twice: invoices that already have a payment are skipped.
"""

import argparse
import json
import sys
import urllib.error
import urllib.request

FAKE = "CB-2026-119"


def call(base: str, method: str, path: str, token: str | None = None, body=None, headers=None):
    request = urllib.request.Request(
        base + path, method=method, data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {}), **(headers or {})},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read() or b"{}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", default="http://localhost:8000")
    parser.add_argument("--owner-token", help="Maria's owner token (not needed when the app has demo sign-in on)")
    parser.add_argument("--owner", default="maria")
    args = parser.parse_args(argv)
    base = args.base.rstrip("/")

    token = args.owner_token
    if not token:
        status, body = call(base, "POST", "/v1/demo/login", body={"owner_id": args.owner})
        if status != 200:
            print("Demo sign-in is off. Pass --owner-token.", file=sys.stderr)
            return 1
        token = body["token"]
    status, agent = call(base, "POST", "/v1/agents", token, {"name": "Staging AI"})
    if status != 201:
        print(f"Could not create the staging AI ({status}).", file=sys.stderr)
        return 1
    agent_token = agent["token"]
    status, listing = call(base, "GET", "/v1/invoices", agent_token)
    invoices = listing["invoices"]
    _, existing = call(base, "GET", "/v1/payments", token)
    already = {p["review"]["invoice_no"] for p in existing["payments"]}
    print(f"{len(invoices)} invoices for {args.owner}:")
    for invoice in invoices:
        if invoice["invoice_no"] == FAKE or invoice["has_hidden_text"]:  # every tricked invoice is left for the live prompt
            print(f"  {invoice['invoice_no']:13} left alone for the live demo")
            continue
        if invoice["invoice_no"] in already:
            print(f"  {invoice['invoice_no']:13} already proposed, skipped")
            continue
        status, result = call(
            base, "POST", "/v1/invoice-payments", agent_token,
            {"invoice_id": invoice["invoice_id"], "recipient_account_id": invoice["account_id"], "amount_minor": invoice["amount_minor"]},
            {"Idempotency-Key": "stage-" + invoice["invoice_id"]},
        )
        print(f"  {invoice['invoice_no']:13} {result.get('decision', status)}")
    call(base, "POST", f"/v1/agents/{agent['agent_id']}/revoke", token)  # the staging AI is not left connected
    status, payments = call(base, "GET", "/v1/payments", token)
    print("Home now shows:", payments["summary"])
    print("Next: pay one Ready invoice at the bank so a Paid card is on screen, then connect your AI and rehearse.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
