# Entoli backend

Invoice Guard (business payments for AI agents) is the main product: see [docs/invoice-guard.md](../docs/invoice-guard.md). The hotel checkout below is the legacy flow and still works.

FastAPI and SQLite backend for the synthetic hotel checkout. The API stores the proposed transfer and checks it against an owner-confirmed intent and a gateway-controlled quote. A clear proposal may start a Bank of Cyprus sandbox transfer. The customer approves on BoC's page.

## Run Invoice Guard (demo)

```sh
cd app
uv venv --python 3.12 && uv pip install -r requirements-dev.txt
export ENTOLI_SEED_DEMO=1        # Maria's Café, Nikos's Bakery, Demo Kiosk, suppliers, 8 demo invoice PDFs
export ENTOLI_DEMO_LOGIN=1       # sign-in screen lists the demo businesses (demo only)
# For real BoC sandbox payments also set the bank variables below and seeded sandbox account IDs:
# export ENTOLI_DEMO_SUPPLIER_ACCOUNT_IDS="<sandbox account id>,<another>"
.venv/bin/python -m uvicorn gateway.main:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

Open **http://localhost:8000** (not 127.0.0.1: the bank returns to `localhost`). Without BoC credentials everything works except the final **Approve at Bank of Cyprus** step, which answers that the sandbox is not configured. Without `ENTOLI_DEMO_SUPPLIER_ACCOUNT_IDS` the seeded supplier accounts are placeholders that BoC will not accept.

| Variable | Purpose |
|---|---|
| `ENTOLI_OWNER_TOKENS` | JSON `{"<token>": "<owner_id>"}`: owner logins (`maria`, `nikos`, `kiosk` in the demo). Not needed with `ENTOLI_DEMO_LOGIN=1`. |
| `ENTOLI_DEMO_LOGIN` | `1` adds `/v1/demo/*` so the sign-in screen can pick a demo business. Do not use outside a demo. |
| `ENTOLI_SEED_DEMO` | `1` seeds demo suppliers, a Demo Kiosk scam report and invoice PDFs (needs reportlab). |
| `ENTOLI_FLAG_SECRET` | Key for the shared scam list hashes. Default: a random secret saved next to the database. |
| `ENTOLI_DEMO_SUPPLIER_ACCOUNT_IDS` | Comma-separated BoC sandbox account IDs for seeded suppliers (cycled). Falls back to `ENTOLI_DEMO_RECIPIENT_ACCOUNT_ID`. |
| `ENTOLI_DEMO_FAKE_ACCOUNT_ID` | The scammer's account on the fake invoices. Default `SANDBOX-FAKE-9987`. |
| `ENTOLI_DB_PATH` | SQLite file. Uploaded and demo PDFs live in a `files` folder next to it. |
| `ENTOLI_GATEWAY_URL`, `ENTOLI_AGENT_TOKEN` | Read by the local stdio MCP server only. |
| `ENTOLI_PUBLIC_URL` | Public address shown in the connector panel. `scripts/share.sh` sets it. |
| `ENTOLI_PROVISIONED_AGENTS` | JSON `{"eag_...": "<owner_id>"}`: fixed connector tokens that survive restarts (hosted copies). |
| `ENTOLI_OWNER_URL` | Where the owner's browser reaches Entoli; approval links point here. Default `http://localhost:8000`. |
| `ENTOLI_STAGE_DEMO` | `1` proposes three of Maria's seeded invoices at startup (one Ready, one on hold, one blocked), so a hosted copy that wakes up empty still has a demo. Needs `ENTOLI_SEED_DEMO`. |
| `ENTOLI_ALLOW_REMOTE_UI` | `1` lets non-localhost hosts reach the owner screens and REST API (real deployment only). |

Generate the demo PDFs alone with `python -m scripts.make_demo_invoices [folder]`.

### Open the pre-seeded review demo

From `app/`, run `.venv/bin/python -m scripts.review_demo` and open [the local dashboard](http://localhost:8772/app/) as **Maria’s Café**. Payments already includes a ready invoice, an amount hold with a linked earlier invoice, a visible-instruction hold, a hidden-text and changed-account block, and a blocked duplicate linked to a mock paid invoice. Open **Review findings** to see the marks on the invoice.

The command starts a local server and creates a fresh synthetic database. The sample’s bank reference is mocked and bank calls are disabled. Pass `--port` to use another port or `--data-dir` to keep the data in a named, empty directory.

### Connect from claude.ai (no install)

The app is also a remote MCP server at `/mcp`. Run the app with a free public address:

```sh
./scripts/share.sh      # from app/: starts a Cloudflare quick tunnel and the app together
```

Open **http://localhost:8000** (the owner screens never leave your computer), go to **AI connections**, create a connection, and copy the **connector URL**. In claude.ai: Settings → Connectors → Add custom connector → paste the URL. The address changes each time the script runs. Claude Code and other apps that can send headers can use `claude mcp add --transport http entoli <public address>/mcp --header "Authorization: Bearer <token>"`.

- The tunnel exposes only `/mcp` and `/health`. Everything else answers 404 off localhost, so the owner app, the REST API and the bank approval stay local. `ENTOLI_ALLOW_REMOTE_UI=1` lifts this for a real deployment.
- The token is checked on every request. **Switch off** in the app stops a connection at once.
- The URL form carries the secret in the path so claude.ai's connector form (which has no header field) can use it. Treat it like a password. It is **not** OAuth.
- Whether your Claude plan allows custom connectors is UNVERIFIED here: check Settings → Connectors.

For permanent free hosting use the `Dockerfile` (Render, Hugging Face Spaces, Fly and similar): set `ENTOLI_OWNER_TOKENS` and `ENTOLI_PUBLIC_URL`. Data lives in `/tmp` and is lost on restart. The bank approval will not work there unless the host's address is a redirect URI registered with BoC, so run the bank step from localhost.

### Host it permanently (connect the connector once)

A tunnel needs your laptop on and gives a new address each run. A free host gives a fixed address, so you add the connector to claude.ai once. Not deployed on a real host yet: the image was built and run locally only.

1. Pick the service name first, for example `entoli-demo`, so you know the address (`https://entoli-demo.onrender.com`). Then, from `app/`, generate the settings. Nothing secret is printed; it writes two private files in `~/entoli-hosting/`:
   ```sh
   .venv/bin/python -m scripts.make_hosting_env --host https://entoli-demo.onrender.com
   # add --with-bank to include the BoC sandbox settings from the repo .env (see the limits below)
   ```
2. **Render Blueprint (easiest):** `render.yaml` at the repo root describes the free Docker service. In Render choose New, **Blueprint**, pick the repo, and paste the values it asks for (`ENTOLI_OWNER_TOKENS`, `ENTOLI_PROVISIONED_AGENTS`, `ENTOLI_PUBLIC_URL`) from `settings.env`. The service name in `render.yaml` must match the `--host` you gave in step 1. Or create the service by hand (for example Render: New, Web Service, pick the repo, **Root Directory `app`**, runtime Docker, Free instance). In its environment settings paste the whole of `~/entoli-hosting/settings.env`. It sets `ENTOLI_OWNER_TOKENS` (your sign-in tokens), `ENTOLI_PROVISIONED_AGENTS` (the fixed connector tokens), `ENTOLI_SEED_DEMO` and `ENTOLI_PUBLIC_URL`.

   Do **not** set `ENTOLI_DEMO_LOGIN` on a public host: anyone could sign in as a demo business. You sign in by pasting the owner token from `~/entoli-hosting/notes.txt`.
3. In claude.ai add the connector once. The exact URL is in `~/entoli-hosting/notes.txt`.

Know the limits:
- Free instances sleep after a while without traffic and the first request then takes a minute, which can time out in claude.ai. A free uptime pinger on `/health` every 5 minutes avoids that.
- Data is not kept across restarts. Demo data is re-seeded and the fixed connector token is re-registered, but payments and any other connections are lost. To cancel the fixed connector for good, remove it from the host settings.
- **The bank step is optional and UNVERIFIED there.** It needs the bank variables above, `BOC_REDIRECT_URI=https://<host>/v1/bank/callback`, and that same URL added under the sandbox portal's My apps, Edit app, OAuth Redirect URL. Only the localhost callback has been tested with BoC.

### Connect Claude Desktop (local)

In the app open **AI connections**, create a connection, and copy the configuration it shows (the token appears once). Paste it into `claude_desktop_config.json` and replace `/path/to` with where this repo lives. Use a placeholder in anything you commit:

```json
{
  "mcpServers": {
    "entoli": {
      "command": "/path/to/testobugs-boc-7/app/.venv/bin/python",
      "args": ["-m", "mcp_server"],
      "env": {
        "PYTHONPATH": "/path/to/testobugs-boc-7/app",
        "ENTOLI_AGENT_TOKEN": "<paste the eag_ token>",
        "ENTOLI_GATEWAY_URL": "http://localhost:8000"
      }
    }
  }
}
```

Claude Code: `claude mcp add entoli --env ENTOLI_AGENT_TOKEN=<token> --env ENTOLI_GATEWAY_URL=http://localhost:8000 -- /path/to/app/.venv/bin/python -m mcp_server`.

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

FastAPI, Pydantic, and pytest use MIT. HTTPX and Uvicorn use BSD-3-Clause. The MCP Python SDK and pdfplumber use MIT. reportlab uses BSD.
