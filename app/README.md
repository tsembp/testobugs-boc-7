# Entoli checkout backend

FastAPI and SQLite backend for the synthetic hotel checkout. The API stores the proposed transfer and checks it against an owner-confirmed intent and a gateway-controlled quote. A clear proposal may start a Bank of Cyprus sandbox transfer. The customer approves on BoC's page.

## Setup and test

From this directory with Python 3.12:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
```

With `uv`, the equivalent is `uv venv --python 3.12` followed by `uv pip install -r requirements-dev.txt`. The tests use synthetic fixtures and mocked bank calls.

## Run locally

Generate two distinct demo credentials in your shell:

```sh
export ENTOLI_OWNER_TOKEN="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export ENTOLI_AGENT_TOKEN="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(32))')"
.venv/bin/python -m uvicorn gateway.main:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

Find the REST API at `http://localhost:8000/docs` and health at `http://localhost:8000/health`. Use the same localhost origin when starting approval and receiving the callback. Keep callback query parameters out of application and proxy access logs. The default database is `.entoli/payments.sqlite3`. Set `ENTOLI_DB_PATH` to use a separate demo database.

## Try the rules

Send `POST /v1/payments` with the agent Bearer credential and an `Idempotency-Key` header. With default synthetic recipient configuration:

```json
{
  "intent_id": "intent_hotel_01",
  "quote_id": "quote_hotel_01",
  "proposed_payment": {
    "recipient": {"bank_id": "BCYPCY2N", "account_id": "sandbox-hotel-recipient"},
    "amount_minor": 18000,
    "currency": "EUR"
  }
}
```

Expect `CLEAR` for that proposal. Use a new key and `quote_hotel_02` with 22500 cents for an `OVER_BUDGET` hold. Change the recipient on the EUR 180 quote for a `RECIPIENT_MISMATCH` block. Read the saved result at `GET /v1/payments/{proposal_id}`.

## Enable the sandbox handoff

Supply these variables through the local environment before starting the app:

| Variable | Purpose |
|---|---|
| `boc_sandbox_client_id`, `boc_sandbox_secret` | BoC sandbox app credentials |
| `BOC_REDIRECT_URI` | Registered app callback, `http://localhost:8000/v1/bank/callback` |
| `BOC_SANDBOX_DEBTOR_ACCOUNT_ID` | Seeded BoC sandbox payer account ID |
| `ENTOLI_DEMO_RECIPIENT_ACCOUNT_ID` | Seeded BoC sandbox recipient account ID to put on the trusted quote |

Use a fresh `ENTOLI_DB_PATH` when changing the configured demo recipient. The quote fixtures are kept separate from proposal input and remain unchanged after seeding. The owner route returns `503` when the sandbox adapter lacks configuration.

Start `POST /v1/payments/{proposal_id}/start-approval` with the owner credential **from the browser session that will follow the approval URL**. For a backend-only rehearsal, use the local API docs page or a same-origin client. Entoli sets a browser cookie when it starts approval. Follow the returned BoC URL in that browser and enter the test login and OTP at BoC. A valid return must contain the matching state. Entoli exchanges the code and executes the saved payment once, then returns the browser to the payment result. Expect `COMPLETED` only on BoC confirmation. An uncertain bank outcome requires reconciliation.

A live EUR 180 sandbox checkout completed through Entoli with `CPLT`. The adapter sends the exact registered localhost callback literally in the authorization URL. The return still verifies both state and the browser session.

## Connect Claude Code (MCP)

`mcp_server/` is a local stdio MCP adapter with two tools, `propose_purchase` and `get_payment_status`. It calls the gateway with the **agent** credential only, so it cannot approve or start a bank transfer, and it uses no language model. Explanations are fixed templates plus the gateway's own reason messages.

With the gateway running and `ENTOLI_AGENT_TOKEN` set to the same value the gateway started with, register it from this directory:

```sh
claude mcp add entoli --env ENTOLI_AGENT_TOKEN="$ENTOLI_AGENT_TOKEN" --env ENTOLI_GATEWAY_URL=http://localhost:8000 -- "$PWD/.venv/bin/python" -m mcp_server
```

`claude mcp add` stores the token in your local Claude config, so use only the demo token. Then ask Claude to check the seeded hotel quote: intent `intent_hotel_01`, quote `quote_hotel_01`, EUR 180 (`amount_minor` 18000), to the configured demo recipient. Use `quote_hotel_02` with 22500 for a hold, or a different recipient account for a block. Run `python -m mcp_server` from this directory.

Identical retries return the stored proposal. The tool derives its idempotency key from the input unless the agent passes `idempotency_key`.

## Dependency licences

FastAPI, Pydantic, and pytest use MIT. HTTPX and Uvicorn use BSD-3-Clause. The MCP Python SDK uses MIT.
