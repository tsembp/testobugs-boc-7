# Entoli

TestoBugs, Team 9 at BoC Fintech Hackathon 7.0 in Nicosia, 27–29 November 2026.

Entoli checks payments proposed by a customer's AI agent. The first demo uses a hotel booking. The gateway compares the proposed transfer with the customer's confirmed request and a trusted merchant quote, then explains whether to clear, hold, or block it. The customer authorizes a cleared transfer at Bank of Cyprus.

## Current status

The product is now **Invoice Guard** ([spec](docs/invoice-guard.md)): businesses connect an AI that reads invoices and proposes supplier payments; Entoli checks them and the owner approves once at BoC. The earlier **individual hotel checkout** below remains as the legacy flow.

The agreed MVP was **individual checkout, backend first**. The team manually completed a single payment in the BoC sandbox after bank login and OTP. That test used a manual authorization-code handoff. The first Entoli backend implements proposal classification, bank initiation, and the callback. A live EUR 180 sandbox checkout completed through Entoli with bank status `CPLT` and a saved reference. The MCP adapter and frontend are planned. The hotel quote and any reservation confirmation in the demo are synthetic. See the [handoff](docs/implementation.md) for the latest implementation state.

Run the backend and tests using the [application setup guide](app/README.md).

## Where to start

| Document | Contents |
|---|---|
| [Agent guide](AGENTS.md) | Reading order, workspace rules, and evidence labels |
| [Product specification](docs/product-spec.md) | Customer flow, classification, and hotel demo |
| [Backend specification](docs/backend-spec.md) | Data, API, payment lifecycle, and frontend/MCP boundaries |
| [Implementation and handoff](docs/implementation.md) | Work split, test scenarios, actual progress, and open issues |
| [BoC sandbox integration](docs/boc-api.md) | App setup, exact payment sequence, Postman findings, and earlier API tests |
| [Historical notes](notes/) | Business batch design, API test evidence, and hackathon research |
| [References](reference/) | Read-only bank and event material |

The GitHub repository is the private team workspace. Application code goes under `app/`, the team's public submission scope under CC BY-SA 4.0. Git ignores local `.env` files. Keep bank credentials in the environment.

Friday milestones are the F1 form at 19:00 and mentoring at 19:30. The F2 submission window is Sunday 29 November, 14:00–15:00. Stop coding at 15:30. Finals are 16:30–19:30 at the IDEA Innovation Center. Judging weights are technology and integration 40%, impact and business 40%, and innovation 20%.
