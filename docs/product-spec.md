# Entoli product specification

Status: agreed MVP scope on 27 November 2026. Team: TestoBugs, Team 9.

## Product

A customer asks their AI assistant to book a hotel or buy tickets. The agent finds an offer and proposes the payment over MCP. Entoli compares it with the customer's confirmed purchase request and an independently retrieved merchant quote. It explains what matched or changed before the customer decides whether to continue to BoC.

The customer can delegate preparation while keeping control of the recipient, dates, and cost. The bank owns final payment authorization. The merchant owns inventory and reservation confirmation.

## First demo

Start with a hotel booking, in EUR, paid by a single bank transfer. The merchant, quote, and booking data are synthetic. The transfer shown runs between seeded BoC sandbox accounts.

1. The customer confirms the selected hotel, 12–14 December 2026, two guests, and a merchant total of up to EUR 200. A seeded, confirmed intent can stand in for the confirmation screen during backend development.
2. The agent finds a synthetic offer and sends the intent ID, quote ID, and proposed amount, currency, and recipient.
3. Entoli loads its own record of the confirmed intent and the merchant quote. The gateway owns the synthetic quote store. An authenticated merchant or payment provider would supply that record in a future pilot.
4. The agent and owner see the decision and reason. The owner sees the hotel, dates, guests, merchant total, and recipient, with account details masked as appropriate.
5. For a clear proposal, the customer selects **Continue to Bank of Cyprus**. BoC displays the payment and handles login, OTP, and authorization.
6. Entoli displays **Payment completed** after the bank confirms it. **Booking confirmed** requires separate merchant confirmation. Label any merchant confirmation shown during the hackathon as simulated.

Tickets can reuse the flow later. The ticket equivalent of hotel dates and guest count is the event, performance date, and ticket quantity.

## Synthetic scenarios

| Scenario | Trusted source and proposal | Result |
|---|---|---|
| Correct checkout | Same hotel, dates, two guests, EUR 180, and the quoted recipient | **Clear.** Matches the confirmed purchase request and quote. |
| Higher price | Refreshed EUR 225 quote, with the other fields matching a request capped at EUR 200 | **Hold.** The merchant total exceeds the confirmed budget. |
| Changed destination | Same hotel, dates and EUR 180, with a different recipient account | **Block.** The destination differs from the merchant quote. |
| Repeat purchase payment | A fresh proposal for a purchase already paid or with an unresolved bank attempt | **Block.** The purchase already has a completed or pending payment. |
| Expired quote | The merchant quote has expired | **Hold.** Get a fresh quote. |

The EUR 200 limit covers the merchant total, including charges in the quote. Display a separate BoC transfer charge as a bank charge when one is returned. BoC shows approval details to the customer.

Agent-supplied text can help explain the request. Classification uses structured fields, independently retrieved records, and gateway state. Budget or booking changes require an explicit owner-confirmed revision and a fresh check.

## Scope and evidence

- Gateway, deterministic checks, single-payment sandbox adapter and callback first, then local MCP and the review UI.
- Business batches, account management, card checkout, refunds, live merchant integrations, and Jinius are follow-on work. The demo merchant accepts bank transfers.
- The verified bank evidence is a manual transfer through login, OTP, and `CPLT`. The Entoli callback and synthetic quote fixtures pass offline tests. Live callback verification and the MCP and UI clients are tracked in the handoff.
- Show the source behind each decision. A pilot can measure preparation and review time, genuine issues caught, and legitimate payments held for review.

See [backend specification](backend-spec.md), [implementation handoff](implementation.md), and [BoC sandbox integration](boc-api.md).
