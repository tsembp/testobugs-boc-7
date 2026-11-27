# AGENTS.md
Instructions for AI coding agents (Claude Code, Codex, etc.) working in this repo. Read `README.md` first for status and the file map.

## Project
Hackathon project for BoC Fintech Hackathon 7.0 (27–29 Nov 2026). Working names: **Entoli** (gateway and story) on **Payment Run Guard** (checks and batch flow). A safety layer between AI assistants and Bank of Cyprus: AI prepares supplier payments, deterministic rules check each one for scams and mistakes, risky ones are held, the owner approves once in the bank. Fallback idea: Collecta NARROW (`notes/ideas/`).
The final name, stack and architecture are **not decided yet**. Do not assume them; check `notes/ideas/` and ask.

## Where things live
- `app/`: all project code. **Only this folder is published.** Build here.
- `notes/`: private team notes. `notes/findings/boc-sandbox-findings.md` has verified API requests and quirks. Read it before touching BoC code.
- `reference/`: third-party docs (BoC API guide, B2B OpenAPI file). Read-only.
- `scratch/`: throwaway files. Never commit.
Do not edit `reference/`. Do not move files without asking.

## Hard rules
1. **Secrets:** credentials are in `.env` (`boc_sandbox_client_id`, `boc_sandbox_secret`). Never print, log, paste, hardcode or commit them or any token. Read them from the environment only. Do not read `.env` unless a task needs the variable names, and then show names only.
2. **Sandbox only.** No real payments, no real customer data, no real ID documents, no contact with real people. Do not call production BoC URLs.
3. **Public repo, CC BY-SA 4.0.** Code in `app/` will be public. Do not copy proprietary or licensed code, and do not paste third-party text into it. Note the licence of any dependency you add.
4. **Be honest about what is real.** Label components as live, sandbox, synthetic, mocked or planned (in code comments, README and demo text). Never present a mock as working. Never invent statistics, API endpoints, fields or test results; if unsure, say so and check `notes/findings/` or the OpenAPI file.
5. **AI must not decide payments.** Payment checks are deterministic rules. A language model may only read documents and explain results, and it can never release or approve a payment. Every payment needs human approval at the bank. **The gateway must run with no model at all:** the AI client (Claude Code CLI) reads invoices and sends structured data; the gateway returns reason codes and template messages. No Anthropic API key is required for the core.
6. **Ask before** destructive actions, large refactors, new dependencies, or anything outside `app/`.

## BoC sandbox quick facts (details in `notes/findings/boc-sandbox-findings.md`)
- Base: `https://sandbox-apis.bankofcyprus.com/df-boc-org-sb/sb/psd2`. Two tokens: client-credentials (accounts, statements, initiate payment, B2B batches) and authorization-code (activate subscription, execute a single payment).
- The signing helper needs the header `tppId: singpaymentdata`.
- Single payments need a human login (test user 999999 / 112233) and OTP; the invoice reference goes in `paymentDetails` and appears as the statement `description`.
- B2B batches (`POST /v1/massPayments`) end at `PDNG`; the sandbox accepts invalid payments, so our own checks must catch them.
- There is no payment-link API. Jinius API access is unverified.

## Working style
- Small, reviewable changes. Run the project's tests or at least the app before saying something works; report failures plainly.
- Match the surrounding code's style. Keep comments sparse and useful.
- Keep time in mind: the build window ends Sun 29 Nov 15:30 (Stop Coding). Prefer the simplest thing that works end to end; cut scope before adding features.
- **Stack (approved 27 Nov):** Python 3.12 + FastAPI + SQLite, `httpx`, MCP Python SDK (stdio first), optional `anthropic` SDK later (not needed for the core), React + Vite + TypeScript + Tailwind dashboard with SSE, `pytest`, `uv`. Layout and API contract: `notes/design/gateway-design.md`. Install and test commands: **TBD** (add them when `app/` has a skeleton).
