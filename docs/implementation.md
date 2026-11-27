# Implementation and agent handoff

Baseline checked 27 November 2026. Update this living record as code lands. Start with the [product spec](product-spec.md), [backend contract](backend-spec.md), and [BoC API guide](boc-api.md).

## What exists

| Item | Status | Evidence or next action |
|---|---|---|
| Private workspace and references | In place | The root repository tracks team notes and references. At this baseline `app/` contains only its directory placeholder. |
| Accounts and B2B sandbox spike | Manually verified | Accounts and statements worked on consented accounts. Batches reached `PDNG`. Background for later business work. |
| Personal sandbox transfer | Manually verified | Team exercised sign, initiate, BoC login and OTP, authorization-code exchange, and execute through `CPLT`. The code handoff was manual. |
| Bank client and Entoli callback | Planned | Verify the registered callback and OAuth state round trip from the demo browser. |
| Intent and quote fixtures, rules, and SQLite | Planned | Build structured inputs for clear, hold, and block. |
| MCP and frontend | Planned | Connect to the proven REST flow. |
| Jinius access | Unverified | Historical [integration findings](../notes/findings/jinius-findings.md). No dependency for personal checkout. |

## Two-person backend split

| Owner | Builds | Hands off |
|---|---|---|
| **Bank integration** | FastAPI entry point, BoC client, owner-only start-approval route, callback, and bank attempt transitions | A cleared proposal goes through BoC approval and comes back with a stored status and bank reference. |
| **Proposal and classification** | Intent and quote fixtures, SQLite schema, proposal routes, deterministic decisions, tests, and safe review output | Persisted clear, hold, or block decisions and a lookup of checked payment fields for an authorized owner and the bank integration. |

Use branches such as `codex/boc-single-payment` and `codex/purchase-checks`. The bank integration owner owns the FastAPI entry point. The classification owner builds a separate router and owns the proposal schema. Agree on changes to the [shared contract](backend-spec.md#rest-contract) before relying on them.

Proposed layout:

```text
app/
  gateway/
    main.py            FastAPI entry point and router wiring
    boc/               Bank client and payment routes
    purchases/         Proposal contract, persistence, and rules
  seed/                Synthetic intents and hotel quotes
  tests/               Rules, routes, and adapter tests
  mcp_server/          MCP adapter after the backend milestone
  dashboard/           Frontend after the backend milestone
```

## Build order

1. Agree on the synthetic hotel fixture and payment handoff. The bank side uses a locally seeded clear proposal while the other side implements the classifier.
2. In parallel, build the proposal route and test the BoC browser callback. Record the exact registered URI, browser binding, and outcome. Use synthetic records and sandbox requests.
3. Merge the backend halves. Use the stored clear proposal as the bank input. Rehearse through REST and check successful, blocked, and held cases.
4. Connect local stdio MCP to the same endpoints, then add the owner review page. Keep a labelled scripted REST fixture for demo recovery. Label any merchant confirmation as simulated.

The shell had Python 3.13 on PATH at the last check, with Python 3.12 available in the local Codex runtime and `uv` absent from PATH. The target remains Python 3.12. Add actual setup, run, and test commands once a project manifest and entry point exist.

## First milestone acceptance

- A legitimate EUR 180 proposal under a EUR 200 limit clears. The EUR 225 quote and expired quote hold. A different recipient and a confirmed duplicate block.
- The agent can propose and read only its permitted records. Owner approval is denied for agent credentials. Held and blocked proposals make zero bank calls.
- A clear proposal opens BoC approval. The customer enters OTP there, then returns to the correctly correlated Entoli attempt. BoC returns `CPLT`, and Entoli stores its bank reference.
- Repeated proposals and callbacks are safe. An ambiguous bank result leaves a reconciliation state. Verify permission, state, replay, and timeout paths with local HTTP mocks and record one customer-approved sandbox transfer.
- Record the command and outcome. Label fixture, mocked HTTP, and live sandbox evidence.

## Open questions

- Which exact callback URL does the sandbox app accept? Does the bank preserve OAuth `state` and can we bind it to the original browser session?
- Can the collection's payment-status request reconcile an uncertain execute response? Confirm credentials, headers, and the response schema.
- How should the review screen present a separate BoC charge, if one appears?
- Which independently authenticated quote and booking-confirmation source could a future merchant pilot supply?

## Handoff convention

On each increment, update the corresponding row. Record affected paths, commands and actual outcomes, fixture or sandbox evidence, known gaps, and the next concrete step. Put contract changes in the backend spec and newly verified bank behaviour in the BoC guide. Keep credentials, OTPs, codes, tokens, and signing bodies out of handoffs.
