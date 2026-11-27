# Individual checkout backend specification

Status: implemented REST API for the individual checkout sandbox MVP. The bank approval flow completed a live EUR 180 sandbox transfer through Entoli. See the [application setup](../app/README.md), [BoC integration guide](boc-api.md), and [verified result](implementation.md#live-payment-completion).

## Components and permissions

| Component | Responsibility |
|---|---|
| FastAPI gateway | Owns actor permissions, REST routes, policy checks, payment lifecycle, and persistence. |
| SQLite | Stores confirmed purchase intents, trusted quote fixtures, proposals, bank attempts, and safe audit metadata. |
| BoC client | Gets app credentials from the environment, signs and initiates a transfer, builds the approval URL, exchanges the callback code, and executes the saved payment. |
| MCP adapter (planned) | Translates agent proposal and status tools into gateway REST calls. |
| Frontend (planned) | Confirms the customer request, displays the review, takes the user to BoC, and reads the outcome. |

Use distinct authenticated customer and scoped agent identities. Derive the owner from authentication and enforce owner and agent permissions on every lookup. The demo seeds an already-confirmed intent. The customer starts payment approval. The agent can propose a payment and read its permitted status. The gateway loads the trusted quote independently and checks its purchase or owner binding when present. It keeps bank credentials and authorization material on the server.

For the first backend slice, seed a demo owner, scoped agent, confirmed intent, and synthetic quotes. Development credentials can exercise the route permissions. The browser callback still needs a server-verifiable binding to the initiating customer session.

## Data and identifiers

- **Purchase intent:** immutable owner-confirmed record with intent ID, purchase ID, owner ID, property ID, ISO check-in and check-out dates, guest count, currency, and maximum merchant total in minor units. Confirm a new revision when a material field changes. Revisions share a purchase ID.
- **Merchant quote:** gateway-controlled record with quote ID, property and merchant IDs, dates, guest count, total in minor units, currency, canonical recipient, optional reservation reference, and expiry. Look it up by ID. Check expiry using server time in UTC.
- **Proposal:** immutable request with owner and agent identities, intent and quote IDs, proposed transfer, decision and reason codes, checked recipient and amount, and creation time. Use integer minor units in Entoli and convert to bank format in the adapter.
- **Bank attempt:** proposal and owner IDs, frozen transfer details, bank payment ID when available, callback correlation, payment status, safe bank result code, and bank reference. Hash OAuth `state` at rest, bind it to the initiating session, and make it expire after a short period and after one use.
- **Review and audit data:** the proposal stores actor, proposal ID, decision, reasons, and creation time. The bank attempt stores its current status and safe result. Review responses mask account identifiers. Keep authorization codes, tokens, signed bodies, and customer login details out of logs.

The first payment fixture uses seeded sandbox accounts and the account-ID shape from the team's working test. Source the payer mapping from backend sandbox configuration. Treat an agent-supplied destination as a proposed value. The adapter uses the checked recipient saved by the gateway.

## Decision rules

Use deterministic rules and stable reason codes with short explanations. A block takes precedence over a hold. A proposal clears when the required records resolve, the quote has a positive total, the payment matches those records, and the purchase remains eligible.

| Decision | Code | Trigger |
|---|---|---|
| Block | `RECIPIENT_MISMATCH` | The proposed bank identifier or recipient account differs from the trusted quote. |
| Block | `DUPLICATE_PAYMENT` | This purchase or quote already has a completed transfer or an active or unresolved bank attempt on another proposal. |
| Block | `INVALID_AMOUNT` / `CURRENCY_MISMATCH` | A parseable amount is nonpositive, or the currency conflicts with the intent or quote. The initial currency is EUR. |
| Hold | `OVER_BUDGET` | The quoted merchant total exceeds the confirmed limit. |
| Hold | `DETAILS_MISMATCH` | The quoted hotel, stay dates, or guest count differ from the confirmed request. |
| Hold | `AMOUNT_MISMATCH` | The proposed amount differs from the quote total. |
| Hold | `QUOTE_UNAVAILABLE` / `QUOTE_EXPIRED` | The quote could not be retrieved or is no longer valid. |

Malformed input is a schema error. A confirmed intent is required to propose a payment. Resolve a hold through a corrected quote or a new owner-confirmed intent revision, then submit a fresh proposal. A block stays attached to the original proposal.

## REST contract

Run the backend from `app/` using the [setup guide](../app/README.md). The demo API uses `http://localhost:8000`. FastAPI serves Swagger at `/docs` and generated schema at `/openapi.json`. Use this page for the browser callback and result routes, which are omitted from Swagger.

Authenticated requests use `Authorization: Bearer <token>`. Set `ENTOLI_AGENT_TOKEN` and `ENTOLI_OWNER_TOKEN` to distinct local values. The agent creates proposals and reads its own. The owner reads the owned proposal and starts approval. Bank callback and result routes use the initiating browser session cookie. Keep credentials in local configuration.

| Method and path | Auth | Success |
|---|---|---|
| `GET /health` | Public | `200` with `{"status":"ok"}`. |
| `POST /v1/payments` | Scoped agent | `201` with a stored decision and review summary. An identical retry returns `200` with the same proposal and its current bank status. |
| `GET /v1/payments/{proposal_id}` | Owner or originating agent | `200` with the stored decision, review, and payment status. |
| `POST /v1/payments/{proposal_id}/start-approval` | Owner | `200` with `approval_url` and `AWAITING_BANK_APPROVAL`. The first response sets an HttpOnly, SameSite=Lax browser cookie. |
| `GET /v1/bank/callback` | Browser session and matching OAuth state | `303` redirects to the clean bank-result path after processing a bank code or a supported approval error. |
| `GET /v1/payments/{proposal_id}/bank-result` | Initiating browser session | `200` with proposal ID, payment status, and an optional bank reference or safe failure code. |

### Create and read a proposal

Send `Content-Type: application/json` and `Idempotency-Key: <client-generated-key>` with the agent credential. Use a new key for each new proposal. Keys are scoped to the calling owner and agent. A reused key with changed input returns `409`.

Default synthetic fixture request:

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

A successful classification returns the stored proposal in this shape:

```json
{
  "proposal_id": "example-proposal-id",
  "decision": "CLEAR",
  "reasons": [],
  "payment_status": "NOT_STARTED",
  "review": {
    "property_id": "hotel-demo",
    "check_in": "2026-12-12",
    "check_out": "2026-12-14",
    "guest_count": 2,
    "merchant_name": "Demo Hotel",
    "amount_minor": 18000,
    "currency": "EUR",
    "masked_recipient": "••••ient",
    "masked_proposed_recipient": "••••ient"
  }
}
```

`amount_minor` is an integer in cents. For held or blocked proposals, `decision` is `HOLD` or `BLOCK` and `reasons` contains objects with a stable `code` and a human-readable `message`. When a trusted quote resolves, the review amount and checked recipient come from that quote. If the quote is unavailable, `merchant_name` and `masked_recipient` can be null. Creation and review make zero bank calls.

The default intent cap is EUR 200. `quote_hotel_01` is EUR 180, and `quote_hotel_02` is EUR 225. A changed recipient on the EUR 180 quote yields `RECIPIENT_MISMATCH`. When the bank adapter is configured with a seeded sandbox recipient, use that configured account in the demo request. A user-facing intent confirmation endpoint is planned.

### Start approval and read the bank result

1. Call `POST /v1/payments/{proposal_id}/start-approval` with the owner Bearer credential and an empty body. The gateway uses the checked details stored on the clear proposal. Open the returned `approval_url` in the same browser session that made the request. For the verified localhost setup, open Entoli on `http://localhost:8000` so the cookie is available when BoC returns.
2. BoC sends the browser to the registered `/v1/bank/callback` with `state` and either `code` or an approval `error`. Entoli checks the state and session, performs any needed bank calls, and redirects the browser to `/v1/payments/{proposal_id}/bank-result`.
3. Read the outcome at the bank-result URL with the session cookie, or fetch `GET /v1/payments/{proposal_id}` with authorized credentials. A completed transfer includes `bank_reference`. A known failed approval may include `failure_code`, such as `BANK_BAD_STATE`, `APPROVAL_CANCELLED`, or `APPROVAL_EXPIRED`.

Example completed bank result, with a placeholder reference:

```json
{
  "proposal_id": "example-proposal-id",
  "payment_status": "COMPLETED",
  "bank_reference": "<bank-reference>"
}
```

| HTTP result | Meaning |
|---|---|
| `401` / `403` | Missing or invalid credentials, or the wrong user role. |
| `404` | Unknown or out-of-scope intent or proposal, or bank result unavailable to this browser session. |
| `409` | An idempotency conflict, an ineligible or expired proposal, or an existing payment attempt. A repeat approval from the same browser during a valid pending attempt returns the original approval URL. |
| `422` | Request schema error. Validation details omit submitted values. |
| `400` | The callback parameters or browser binding are invalid. |
| `502` | BoC did not confirm initiation or its response requires review. Check the stored payment status before retrying. |
| `503` | The BoC sandbox adapter is unavailable, usually because configuration is incomplete. |

## Payment lifecycle

Keep classification separate from payment status. The normal path is `NOT_STARTED → INITIATING → AWAITING_BANK_APPROVAL → EXECUTING → COMPLETED`. Use `FAILED` for a known failure and `NEEDS_RECONCILIATION` for an uncertain outcome. Record `COMPLETED` on confirmed bank evidence such as `CPLT`.

1. On owner start, atomically recheck and reserve the purchase and quote. Freeze the outgoing transfer in storage. Keep the bank HTTP request outside the transaction.
2. Save the bank payment ID after initiate. Bind approval to that ID, proposal, and initiating browser session. Configure the callback and status destination server-side.
3. On a valid callback, atomically claim the pending attempt before exchanging or executing. A replay shows the current state. A bound BoC `badstate` return records `BANK_BAD_STATE` without exchanging a token or executing. Suppress or redact callback query parameters in application and proxy request logs.
4. On a timeout where the bank may have accepted the request, preserve the same attempt and reconcile before retrying. Validate any bank status endpoint in the sandbox before relying on it.

## Later clients

MCP exposes `propose_purchase` and `get_payment_status` as thin clients of the proposal and read routes. Its permissions stay at the agent level. It uses the same idempotency contract.

The first frontend is one owner review page with booking details, amount, decision, reasons and bank status. It displays the BoC button when eligible and reads the stored status when the user returns. Use the verified REST flow as the integration contract. See [implementation and handoff](implementation.md).
