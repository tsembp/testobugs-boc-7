# Individual checkout backend specification

Status: initial implementation contract for the agreed MVP. This is Entoli's proposed API. See the [BoC integration guide](boc-api.md) for the bank's separately verified API.

## Components and permissions

| Component | Responsibility |
|---|---|
| FastAPI gateway | Owns actor permissions, REST routes, policy checks, payment lifecycle, and persistence. |
| SQLite | Stores confirmed purchase intents, trusted quote fixtures, proposals, bank attempts, and safe audit metadata. |
| BoC client | Gets app credentials from the environment, signs and initiates a transfer, builds the approval URL, exchanges the callback code, and executes the saved payment. |
| MCP adapter | Translates agent proposal and status tools into gateway REST calls. |
| Frontend | Confirms the customer request, displays the review, takes the user to BoC, and reads the outcome. |

Use distinct authenticated customer and scoped agent identities. Derive the owner from authentication and enforce owner and agent permissions on every lookup. The customer confirms intent and starts payment approval. The agent can propose a payment and read its permitted status. The gateway loads the trusted quote independently and checks its purchase or owner binding when present. It keeps bank credentials and authorization material on the server.

For the first backend slice, seed a demo owner, scoped agent, confirmed intent, and synthetic quotes. Development credentials can exercise the route permissions. The browser callback still needs a server-verifiable binding to the initiating customer session.

## Data and identifiers

- **Purchase intent:** immutable owner-confirmed record with intent ID, purchase ID, owner ID, property ID, ISO check-in and check-out dates, guest count, currency, and maximum merchant total in minor units. Confirm a new revision when a material field changes. Revisions share a purchase ID.
- **Merchant quote:** gateway-controlled record with quote ID, property and merchant IDs, dates, guest count, total in minor units, currency, canonical recipient, optional reservation reference, and expiry. Look it up by ID. Check expiry using server time in UTC.
- **Proposal:** immutable request with owner and agent identities, intent and quote IDs, proposed transfer, decision and reason codes, checked recipient and amount, and creation time. Use integer minor units in Entoli and convert to bank format in the adapter.
- **Bank attempt:** proposal and owner IDs, frozen transfer details, bank payment ID when available, callback correlation, payment status, safe bank result code, and bank reference. Hash OAuth `state` at rest, bind it to the initiating session, and make it expire after a short period and after one use.
- **Audit:** actor, proposal ID, timestamp, safe event type and result. Mask account identifiers on review surfaces. Keep authorization codes, tokens, signed bodies, and customer login details out of logs.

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

The first slice uses seeded intents and quotes. Add an owner-only intent confirmation route when the frontend needs it.

| Method and path | Auth | Behaviour |
|---|---|---|
| `POST /v1/payments` | Scoped agent | Save and classify a proposal. Return `201` with ID, decision, reasons, and payment status. Require an `Idempotency-Key` scoped to the caller. An identical retry returns the saved record with `200`. The same key with changed input returns `409`. Makes zero bank calls. |
| `GET /v1/payments/{proposal_id}` | Owner or scoped agent | Return a safe review summary and payment status. Return `404` for an out-of-scope proposal. |
| `POST /v1/payments/{proposal_id}/start-approval` | Owner | Recheck eligibility and quote freshness, then initiate the exact saved clear transfer. Return `approval_url` and `AWAITING_BANK_APPROVAL` once initiated. Return `409` for a held or blocked proposal before contacting BoC. A retry from the same session during approval returns the existing attempt. |
| `GET /v1/bank/callback` | Verified BoC return bound to owner session | Validate the callback, look up the saved bank payment ID, exchange the code, execute once, persist the result, and redirect to an Entoli status URL without callback parameters. See [callback readiness](boc-api.md#callback-readiness). |
| `GET /v1/payments/{proposal_id}/bank-result` | Initiating browser session | Return only the proposal ID, stored payment status, and available bank reference. This is the backend-only callback landing route. |

Illustrative request with a sandbox placeholder:

```json
{
  "intent_id": "intent_hotel_01",
  "quote_id": "quote_hotel_01",
  "proposed_payment": {
    "recipient": {"bank_id": "BCYPCY2N", "account_id": "<sandbox-recipient-account>"},
    "amount_minor": 18000,
    "currency": "EUR"
  }
}
```

Illustrative hold response:

```json
{
  "proposal_id": "prop_hotel_02",
  "decision": "HOLD",
  "reasons": [
    {"code": "OVER_BUDGET", "message": "The hotel quote is EUR 225. Your confirmed limit is EUR 200."}
  ],
  "payment_status": "NOT_STARTED"
}
```

The review summary carries the merchant and booking details, currency, amount, masked recipient, and bank reference after completion. Return an empty reasons list for a clear proposal.

## Payment lifecycle

Keep classification separate from payment status. The normal path is `NOT_STARTED → INITIATING → AWAITING_BANK_APPROVAL → EXECUTING → COMPLETED`. Use `FAILED` for a known failure and `NEEDS_RECONCILIATION` for an uncertain outcome. Record `COMPLETED` on confirmed bank evidence such as `CPLT`.

1. On owner start, atomically recheck and reserve the purchase and quote. Freeze the outgoing transfer in storage. Keep the bank HTTP request outside the transaction.
2. Save the bank payment ID after initiate. Bind approval to that ID, proposal, and initiating browser session. Configure the callback and status destination server-side.
3. On a valid callback, atomically claim the pending attempt before exchanging or executing. A replay shows the current state. Suppress or redact callback query parameters in application and proxy request logs.
4. On a timeout where the bank may have accepted the request, preserve the same attempt and reconcile before retrying. Validate any bank status endpoint in the sandbox before relying on it.

## Later clients

MCP exposes `propose_purchase` and `get_payment_status` as thin clients of the proposal and read routes. Its permissions stay at the agent level. It uses the same idempotency contract.

The first frontend is one owner review page with booking details, amount, decision, reasons and bank status. It displays the BoC button when eligible and reads the stored status when the user returns. Prove the same endpoints through REST first. See [implementation and handoff](implementation.md).
