# Invoice Guard

A safety layer between any AI agent and Bank of Cyprus for business payments. A business connects its AI. The AI reads invoices and proposes payments. Entoli checks each proposal against things the AI cannot fake, then the owner approves once at BoC. The hotel checkout stays in the code as the legacy flow ([backend spec](backend-spec.md)).

Evidence labels: **VERIFIED** = run in this repo's tests or browser check; **MOCKED** = fake bank in that run; **SANDBOX** = needs BoC sandbox credentials and was not re-run for Invoice Guard; **PLANNED**.

## Who can do what

| Actor | Credential | Can |
|---|---|---|
| Owner | token from `ENTOLI_OWNER_TOKENS` (or demo sign-in) | everything below, and is the only one who starts bank approval |
| AI agent | `eag_…` token created by the owner, stored as a SHA-256 hash, shown once | read invoices, propose payments, read its own payments |

Switching an agent off takes effect on its very next request. All data is scoped by business. There is no signup or password login.

## Checks (`gateway/guard/checks.py`, pure and deterministic)

All reasons are returned. Any BLOCK blocks, otherwise any HOLD holds, otherwise CLEAR. No language model decides anything.

| Result | Code | Fires when |
|---|---|---|
| BLOCK | `CONFIRMED_DUPLICATE_INVOICE` | another proposal for the same supplier invoice has a completed, active, or uncertain bank attempt |
| BLOCK | `SCAM_REPORTED` | 2 or more businesses reported the account, or this business did |
| BLOCK | `BANK_ACCOUNT_CHANGED` | the invoice's account differs from the supplier's saved account |
| BLOCK | `HIDDEN_INSTRUCTIONS` | the PDF has text a person cannot read (contrast under 1.3:1 with what is behind it, under 4 pt, off the page) or instruction-like text in its properties or annotations. The owner sees the text; the AI does not. |
| BLOCK | `DOESNT_MATCH_INVOICE` | the AI's account or amount differs from the invoice |
| HOLD | `SCAM_REPORTED` | exactly one other business reported the account |
| HOLD | `NEW_SUPPLIER` | no supplier of that name (or link) in the owner's list |
| HOLD | `UNUSUAL_AMOUNT` | more than 2x the supplier's usual amount |
| HOLD | `DUPLICATE_INVOICE` | the supplier invoice is already in an open proposal without a bank attempt |
| HOLD | `SUSPICIOUS_INVOICE_TEXT` | visible text or a saved invoice field matches instruction patterns directed at an AI or asking to bypass approval, or says the bank details changed. The matching excerpt is shown to the owner, never to the AI |
| HOLD | `OVER_AGENT_LIMIT` | above the optional limit the owner set for that agent |
| HOLD | `FAINT_TEXT` | text that is hard to read: contrast under 2.2:1 or under 6 pt |
| HOLD | `ACTIVE_CONTENT` | the PDF carries attachments or scripts |

Stored values come from the **invoice**, not from the AI. Supplier matching uses the linked supplier or the same name, so leaving the link empty cannot skip the checks. Account IDs keep their case and are compared exactly.

Duplicate detection is scoped by business. It compares the supplier and a normalized invoice number across uploads. Terminal failures and expired, unexecuted approvals allow a fresh proposal. The bank reservation repeats the confirmed duplicate check in the same SQLite transaction used to reserve the attempt.

Auto-report: a BLOCK for `HIDDEN_INSTRUCTIONS` adds the invoice's account to the shared list. A changed bank account is **not** reported automatically, because a real supplier can move banks. Instead the owner can confirm the change (`POST /v1/payments/{id}/accept-account-change`, refused when the invoice also hides instructions or the account has scam reports), which updates the saved supplier so the AI can propose again. An owner can take back their own report (`POST /v1/payments/{id}/withdraw-report`). The list stores `HMAC(ENTOLI_FLAG_SECRET, bank:account)` and never reveals which business reported.

## How an invoice gets in
The owner drops PDFs onto the Invoices screen. Entoli parses supplier, number, bank and amount from the PDF itself, so an AI cannot set them. A known supplier plus every field read means the invoice is added with no manual check; anything suspicious is still added and then blocked or held by the payment checks. A new supplier or an unreadable field goes to the owner. Real intake (email, accounting software) is planned.

## Payment lifecycle

1. `POST /v1/invoice-payments` (agent, `Idempotency-Key`) stores the decision. No bank call.
2. CLEAR: owner presses **Approve at Bank of Cyprus** → `start-approval`.
3. HOLD: owner approves or rejects (`/decision`). Approved HOLD joins step 2.
4. BLOCK: can never be approved. `start-approval` refuses it.
5. `start-approval` re-runs every check. If the account was reported or the supplier's account changed in between, it refuses (409) and the payment shows the new decision. An owner-approved HOLD is also sent back to **Needs you** (approval cleared) when the re-run adds a hold reason the owner had not seen, such as a scam report that arrived after approval. `DUPLICATE_INVOICE` is exempt: it only reflects another open proposal.
6. The existing BoC flow runs: initiate, owner login and OTP at BoC, callback with one-time state bound to the browser, execute once. Amount, recipient and `ENTOLI-<hash>` reference are frozen in `bank_attempts`.
7. `COMPLETED` is recorded only on bank confirmation (`CPLT`) and the invoice becomes `paid`.

## API additions

| Method and path | Auth | Purpose |
|---|---|---|
| `GET /v1/me` | owner | business name |
| `GET/POST /v1/agents`, `PATCH /v1/agents/{id}`, `POST /v1/agents/{id}/revoke` | owner | AI connections, per-agent limit, kill switch |
| `GET/POST /v1/suppliers`, `PUT /v1/suppliers/{id}` | owner | trusted suppliers |
| `POST /v1/invoices/ingest` | owner | drop a PDF: from a saved supplier with every field read it is **added automatically** (`added`), a repeat is skipped (`duplicate`), otherwise `needs_review` with an `upload_id`. Entoli reads the fields itself. |
| `POST /v1/invoices/extract` | owner | raw PDF body → hidden/visible text and prefill guesses |
| `POST /v1/invoices`, `PUT /v1/invoices/{id}`, `GET /v1/invoices/{id}/pdf` | owner | save, edit (unpaid only), view |
| `GET /v1/invoices/{id}/review` | owner | invoice evidence, PDF findings, supplier history, and the original duplicate payment when available. |
| `GET /v1/invoices/{id}/pages/{page}` | owner | static PNG page preview. |
| `GET /v1/invoices`, `GET /v1/invoices/{id}` | owner or agent | list; read (includes `visible_text` and `hidden_text`) |
| `POST /v1/invoice-payments` | agent | propose |
| `GET /v1/payments` | owner or agent | list newest first with a summary |
| `GET /v1/payments/{id}` | owner or its agent | one payment (invoice or hotel) |
| `POST /v1/payments/{id}/decision` | owner | `{"action":"approve"\|"reject"}` |
| `POST /v1/payments/{id}/report-scam` | owner | report the account |
| `POST /v1/payments/{id}/approval-link` | agent | a one-time link for the owner (Ready payments only; held ones after the owner's decision; never blocked) |
| `GET /approve/{token}` | the link | rechecks, starts the bank payment, redirects to BoC. Works once, expires in 10 minutes. |
| `GET /v1/bank/done/{id}` | browser | plain page after the bank: payment completed, waiting, or not paid |
| `POST /v1/payments/{id}/accept-account-change` | owner | confirm a real bank change for a blocked invoice |
| `POST /v1/payments/{id}/withdraw-report` | owner | withdraw your own scam report |
| `GET /v1/activity` | owner | timeline |
| `GET /v1/demo/businesses`, `POST /v1/demo/login` | none | only when `ENTOLI_DEMO_LOGIN=1` |

Payment `state` for screens: `ready`, `needs_you`, `blocked`, `paid`, `in_progress`, `rejected`, `failed`, `reconcile`.

## The AI connector

Besides the local stdio server, the app serves MCP over HTTP at `/mcp` (stateless Streamable HTTP, JSON responses). The agent token goes in `Authorization: Bearer` or in the URL as `/mcp/t/<token>` (for claude.ai, whose connector form has no header field). The token is looked up on every request; a switched-off connection gets 401 immediately, an owner token gets 403. Tools run as that agent through the same REST API.

Off localhost only `/mcp` and `/health` answer (`ENTOLI_ALLOW_REMOTE_UI=1` lifts this), so a tunnel never exposes the owner screens, the REST API or the bank approval. `app/scripts/share.sh` starts a free Cloudflare quick tunnel plus the app. VERIFIED: real MCP client over a public trycloudflare.com address (tools, invoices, CLEAR and BLOCK), the owner screens returning 404 through it, a bad token returning 401, and the Docker image running the same connector. UNVERIFIED: connecting from claude.ai itself, and whether a given Claude plan allows custom connectors. Not built: OAuth (the URL secret is the credential).

## MCP tools

`list_invoices`, `read_invoice`, `propose_payment`, `get_payment_status`, plus the legacy `propose_purchase`. Results include a plain-language `explanation` and `next_step`. Invoice text, including hidden text, is described to the AI as untrusted data.

## The approval link
The AI tool `get_approval_link` asks for a one-time link and the AI shows it to the owner in the chat. The link is stored only as a hash, works once, expires after 10 minutes, and is rechecked when opened (a payment that became blocked or held in between is refused). It carries no amount or account: the bank page shows the values Entoli froze. Opening it does not authorise anything; the owner still logs in and confirms at the bank. It only works on the owner's own address (`ENTOLI_OWNER_URL`, default `http://localhost:8000`), never through the public tunnel.

## What the AI can and cannot see
The AI never receives the text of an invoice or any hidden or faint text, because that text can carry instructions aimed at it. Invoice reads and payment results give it structured fields, reason codes and warning flags only. The owner sees the evidence in the app.

## Owner invoice review

Open **Preview invoice** from Invoices or **Review findings** from a payment. The document shows numbered marks where the PDF parser located hidden text, suspicious visible instructions, or questioned payment fields. A finding can still have an excerpt and a page number when it lies outside the visible page. For a manual invoice, evidence appears without a document preview.

Supplier history compares the current amount with the owner’s saved usual amount and links to earlier invoices. When a confirmed duplicate has an original bank reference, the review links to that payment. The preview uses static page images, and the owner can download the original PDF separately.

## Known limits

- Text detection is a best-effort alarm. It catches low contrast against the real background, small print, off-page text, and instruction-like text in plain sight, in properties and in annotations. It does **not** catch text covered by an image or shape, invisible render modes, transparency or clipping. The guarantee is the design, not the detector.
- The instruction phrase list is fixed and crude, so it can miss rephrased attacks and occasionally flag an honest notice.
- PDF prefill and visible-instruction scanning use heuristics. They can miss text in scanned images or unusual layouts. The preview covers the first 20 pages.
- A supplier's usual amount is set by the owner; it is not learned from history.
- Single bank transfer per payment. Not built: batches, statement reconciliation, real login/signup, email or push notifications.
- Greek covers the interface; reason messages from the backend are English.
- The `lost` figure on the home screen counts completed payments to accounts that 2+ businesses reported. It is a real calculation, not a guarantee.
