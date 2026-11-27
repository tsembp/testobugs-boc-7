# Implementation and agent handoff

Updated 27 November 2026. Update this living record as code lands. Start with the [product spec](product-spec.md), [backend contract](backend-spec.md), and [BoC API guide](boc-api.md).

## What exists

| Item | Status | Evidence or next action |
|---|---|---|
| Private workspace and references | In place | The root repository tracks team notes and references. The API, tests, and setup are under `app/`. |
| Accounts and B2B sandbox spike | Manually verified | Accounts and statements worked on consented accounts. Batches reached `PDNG`. Background for later business work. |
| Personal sandbox transfer | Manually verified | Team exercised sign, initiate, BoC login and OTP, authorization-code exchange, and execute through `CPLT`. The code handoff was manual. |
| Bank client and Entoli callback | Implemented, offline verified | An HTTP-mocked checkout covers both token roles, signing, initiation, the browser-bound callback, and storing the completion reference. Live initiation and the bank review screen were verified. The live return reported `badstate`; see the checkpoint below. |
| Intent and quote fixtures, rules, and SQLite | Implemented, offline verified | Proposal intake, scoped read, deterministic classification, idempotency, and demo seed data. |
| MCP and frontend | Planned | Connect to the proven REST flow. |
| Jinius access | Unverified | Historical [integration findings](../notes/findings/jinius-findings.md). No dependency for personal checkout. |

## Two-person backend split

| Owner | Builds | Hands off |
|---|---|---|
| **Bank integration** | FastAPI entry point, BoC client, owner-only start-approval route, callback, and bank attempt transitions | A cleared proposal goes through BoC approval and comes back with a stored status and bank reference. |
| **Proposal and classification** | Intent and quote fixtures, SQLite schema, proposal routes, deterministic decisions, tests, and safe review output | Persisted clear, hold, or block decisions and a lookup of checked payment fields for an authorized owner and the bank integration. |

Use branches such as `codex/boc-single-payment` and `codex/purchase-checks`. The bank integration owner owns the FastAPI entry point. The classification owner builds a separate router and owns the proposal schema. Agree on changes to the [shared contract](backend-spec.md#rest-contract) before relying on them.

Backend layout and planned client directories:

```text
app/
  gateway/
    main.py            FastAPI app factory and router wiring
    boc/               Bank client and payment routes
    purchases/         Proposal contract, persistence, and rules
  tests/               Rules, routes, and adapter tests
  mcp_server/          MCP adapter after the backend milestone
  dashboard/           Frontend after the backend milestone
```

## Build order

1. Agree on the synthetic hotel fixture and payment handoff. The bank side uses a locally seeded clear proposal while the other side implements the classifier.
2. In parallel, build the proposal route and test the BoC browser callback. Record the exact registered URI, browser binding, and outcome. Use synthetic records and sandbox requests.
3. Merge the backend halves. Use the stored clear proposal as the bank input. Rehearse through REST and check successful, blocked, and held cases.
4. Connect local stdio MCP to the same endpoints, then add the owner review page. Keep a labelled scripted REST fixture for demo recovery. Label any merchant confirmation as simulated.

Setup, commands, sample request, and environment names are in the [backend README](../app/README.md). Run `python -m pytest -q` from `app/` using Python 3.12.

## Verification recorded

- TDD began with missing-module failures for the proposal repository, BoC adapter, and integrated bank flow.
- Python 3.12 suite: **41 passed**. The full checkout test uses HTTPX mock transport on the real BoC adapter. Tests cover scope, hold/block, duplicate proposal and bank attempts, callback state and browser binding, replay, and uncertain initiation and execution.
- Local Uvicorn HTTP smoke check: `GET /health` returned healthy and a scoped `POST /v1/payments` persisted a clear proposal. It used an isolated synthetic database. The command sandbox restricted asyncio thread wakeups, so the offline test run used authorized local execution.

## First milestone acceptance

- A legitimate EUR 180 proposal under a EUR 200 limit clears. The EUR 225 quote and expired quote hold. A different recipient and a confirmed duplicate block.
- The agent can propose and read only its permitted records. Owner approval is denied for agent credentials. Held and blocked proposals make zero bank calls.
- A clear proposal opens BoC approval. The customer enters OTP there, then returns to the correctly correlated Entoli attempt. BoC returns `CPLT`, and Entoli stores its bank reference.
- Repeated proposals and callbacks are safe. An ambiguous bank result leaves a reconciliation state. Verify permission, state, replay, and timeout paths with local HTTP mocks and record one customer-approved sandbox transfer.
- Record the command and outcome. Label fixture, mocked HTTP, and live sandbox evidence.

## Open questions

- The owner confirmed `https://localhost/` and `http://localhost:8000/v1/bank/callback` are registered. Verify whether the bank echoes state to the application callback after OTP.
- Can the collection's payment-status request reconcile an uncertain execute response? Confirm credentials, headers, and the response schema.
- How should the review screen present a separate BoC charge, if one appears?
- An initiation response lost before the browser receives the cookie remains reserved until approval expiry. A process interruption during an in-flight bank request also preserves the reservation. Inspect and reconcile its outcome before making a replacement payment.
- Which independently authenticated quote and booking-confirmation source could a future merchant pilot supply?

## Handoff convention

On each increment, update the corresponding row. Record affected paths, commands and actual outcomes, fixture or sandbox evidence, known gaps, and the next concrete step. Put contract changes in the backend spec and newly verified bank behaviour in the BoC guide. Keep credentials, OTPs, codes, tokens, and signing bodies out of handoffs.

## Pause checkpoint

Branch: `codex/personal-checkout-backend`. Paused on 27 November 2026 after the live callback rehearsal.

- The team confirmed both registered redirect URIs: `https://localhost/` and `http://localhost:8000/v1/bank/callback`.
- BoC accepted live initiation of the synthetic EUR 180 hotel transfer. The review screen showed EUR 180 and a separate EUR 10 sandbox charge. The first approval window expired during sign-in.
- In the fresh authorized rehearsal, BoC returned to the registered localhost callback with a state parameter and `error=badstate`. The response had no authorization code. Entoli returned HTTP 400, did not call execute, and stored no completion reference. The earlier manual `CPLT` test remains separate evidence.
- The temporary localhost rehearsal servers were stopped. The code and 41 passing offline tests are ready to resume.
- First task on return: investigate the provider's `badstate` during the browser approval, confirm the supported state and redirect settings, and repeat one sandbox test with the owner authorizing at BoC. Preserve the original attempt, one-time state validation, and session binding.
