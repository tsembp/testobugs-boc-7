# Entoli (working name): AI Payment Safety Layer for Bank of Cyprus
**BoC Fintech Hackathon 7.0 · IDEA Innovation Center, Nicosia · 27–29 Nov 2026**
*Prepared 26 Nov 2026. Name is a placeholder ("εντολή" = mandate/instruction). Do NOT use "Mandate": Nekuda and Google AP2 already use that term.*

---

## 1. The idea in one line
**Entoli sits between any AI agent and Bank of Cyprus. The AI prepares payments, Entoli checks every one before it reaches the bank, and the human approves once in BoC.**

**Tagline:** *"Your AI does the work. We make sure it's safe. You approve once."*
**Positioning line:** *"Everyone's building AI that spends money. We built the reason a bank can trust it."*

---

## 2. Why this idea (team rationale)
- The team likes: YC **Self-Maintaining APIs**, YC **Company Brain**, **agentic payments**.
- Problem: everyone will build "an AI agent for X", especially payments.
- Our answer: **don't build another agent. Build the trust layer every agent needs to touch a bank.** That combines all three:
  - **Agentic payments** → the gateway agents connect to
  - **Company brain** → business context used to check every payment (suppliers, orders, invoices, rules)
  - **Self-maintaining APIs** → the gateway adapts when BoC's API changes, so agents keep working
- Last year (as TestoBugs, 3rd place) we had a **pure demo, nothing working**. This year the 40% Technology criterion means **everything shown must actually run** on the BoC sandbox.

---

## 3. Judging criteria (from the official guide)
| Criterion | Weight | What they look for |
|---|---|---|
| **Technology / Integration** | 40% | How complete the app is; integration with third-party APIs; features with business value; combining technologies; modern frameworks |
| **Impact / Business model** | 40% | Can BoC / partners / public sector apply it **immediately**? Who and how many does it affect? Fintech impact? Fit with themes? Completeness? Excellent if it matches the tech implementation |
| **Innovation** | 20% | Innovative tech combination; use of open data / APIs; incentives to use; innovative way of solving the problem |

Score 1–5 each, weighted. Pitch: **5–6 minutes** (we plan ~5 min incl. ~90 s demo). Finals Sunday 29 Nov 16:30–19:30.

**Themes we hit:** Open Banking & Embedded Finance · Cybersecurity · AI for Good (fraud prevention) · RegTech & Compliance Automation · Fintech for SMEs.

**Prizes:** 1st €7,000 · 2nd €4,000 · 3rd €2,000 · Jinius €2,000 · Nicosia Smart City €1,000.

---

## 4. The problem (numbers and sources)

### AI is coming to banking in Cyprus
- **BoC launched DANAI on 9 Nov 2026**: Cyprus's first AI banking assistant (built with Avenga), 24/7, Greek + English.
- DANAI features (one source only, DOM): balances, recent transactions, card/payment details, IBAN, loan info. **No payments are listed** in any source we found (we could not confirm "read-only"; one article lists blocking a lost card, which is an action).
- BoC CTO George Koushis: *"…among the pioneers in the adoption of Agentic AI, and this is only the first step."* (confirmed, 9 Nov 2026 articles)
- BoC–Avenga plan: users will be able to **perform transactions** through conversational AI (source: Cyprus Mail, 17 Dec 2025 Avenga announcement; the Nov 2026 articles only say capabilities will expand).
- *Claims verified 27 Nov 2026 in `notes/research/entoli-claims-check.md`; re-open a source before quoting it on a slide.*
- **Gap:** no bank in Cyprus offers a safe layer for AI agents to move money.

### Fraud in Cyprus
- **€10,352,540** in **921** reported online fraud cases in Cyprus in 2025 (Sigmalive, 28 Jul 2026; separate USD/GBP amounts exist and must not be added in). Invoice payment scams are among the types (unverified detail).
- **70%** of fraudulent credit transfers in H2 2025 involved manipulation scams (Sigmalive, 25 Aug 2026). The 75% figure in earlier drafts is from an older period (Finance Magnates, 28 Aug 2025): cite it with its date or use 70%.
- Cyprus had the **highest average fraudulent credit transfer value in the euro area** (CBC, H2 2025, via Sigmalive).
- Payment fraud value **+16% to almost €3.7M** in H2 2025 (CBC, via Sigmalive).
- Scammers impersonate **BoC by name**; a BoC fraud notice dated 6 Aug 2026 exists. The "July 2026 phone-fraud warning" was NOT found: do not claim it.

### Agentic payments globally (validation, not competition to fear)
- Visa Intelligent Commerce (Apr 2025, with Anthropic, OpenAI, Microsoft) and Mastercard Agent Pay: scoped agent credentials with limits; **card rails**.
- Early industry work on **agent identity (Know-Your-Agent)**, a collaboration on common principles (Sept 2026), not a finished standard.
- FIS announced an issuer-facing agentic commerce offering for banks (12 Jan 2026; snippet-level source).
- A vendor opinion piece (ACI, undated) says accountability for agent-initiated transactions is where the market is least ready. Not an industry finding; do not date it.
- Agentic AI was a key theme at **Money20/20 Europe 2026**; TrueLayer joined the FCA's Supercharged Sandbox to test agentic payments (July 2026).

---

## 5. Competitors and how we differ
| Player | What they do | Our difference |
|---|---|---|
| **Payman** | Third-party directories describe spend limits, allowlists and approvals for agents; its own site now pitches AI banking agents for banks (unverified detail) | We sit **inside the bank flow** on **bank transfers (SEPA/B2B)**, not a separate wallet |
| **Skyfire** | Agent identity (KYA) confirmed; budgets/spend limits not confirmed | Same; plus **business context checks** |
| **Nekuda** | "Agentic mandates" SDK (uses the word *mandate*) | Rename; B2B invoice intelligence |
| **Visa / Mastercard** | Agent tokens for **card** payments | We focus on **account-to-account B2B** payments, how Cypriot SMEs actually pay suppliers |
| **BoC DANAI** | AI assistant, read-only | We are the **next step**: safe money movement |
| Other hackathon teams | We cannot know what they build. Do not say what others did. | Say only what we do: our safety is **outside the agent, at the bank side**, so even a fooled AI can't release a flagged payment |

**Never claim "first in the world" or "nobody does this".** Our research found competitors aimed at consumer card purchases and nothing doing deterministic checks on B2B supplier payment runs, but that is absence of search results, not proof. Say: *a bank-side layer for bank-transfer, B2B supplier payments; the next step after DANAI.* ("BoC-native" is not accurate: we are not BoC.)

**Key analogy for judges:** *"Other teams built a driver and promised it drives carefully. We built the traffic lights."* / *"Their AI says 'trust me.' We're the bank saying 'prove it.'"*

---

## 6. BoC sandbox reality (from our verified tests, 26 Nov)
| Capability | Status | What it means for us |
|---|---|---|
| Client-credentials token | ✅ VERIFIED | Accounts, statements, initiate payment, B2B mass payments |
| Consent / subscription | ✅ VERIFIED | `ACTV`, 6 seeded accounts (login 999999 / 112233, OTP 123456) |
| Accounts + statements | ✅ VERIFIED | Balance and transaction reads for agents |
| Single payment + SCA | ✅ VERIFIED end to end | `initiate` → human login + OTP → `execute` → `CPLT`. **Every single payment needs a human.** |
| `paymentDetails` | ✅ VERIFIED | Appears as `description` in both statements → **our audit/reference channel** |
| Pay link | ❌ Not offered | Build our own page if needed |
| B2B mass payments | ✅ create + status VERIFIED | `POST /v1/massPayments` with client token, **no OTP to create** → `PDNG`. Authorisation happens in 1bank (couldn't do in sandbox) |
| Batch validation | ⚠️ Sandbox accepts bad data | Nonexistent creditor, zero amount, reused `endToEndId` all accepted → **our checks add value** (don't claim production lacks them) |
| Jinius | ❓ Unverified | Skip or mock |
| Lending | ❌ None | Not part of this idea |

**Design consequence:** no autonomous payments. **AI prepares → Entoli checks → human approves once.** Mandatory human approval becomes our story: *"The law already requires a human to approve. We make sure what they approve is safe."*

Don't reuse batch filenames `RunTest1` / `RunTest2`. Keep `.env` in `.gitignore` (repo must be public).

---

## 7. Architecture
```
AI agents (Claude, custom bot, future DANAI)
        │  MCP tools            │  REST
        ▼                        ▼
   ┌──── MCP server (thin adapter, no decisions) ────┐
   └─────────────────────────┬────────────────────────┘
                             ▼
   ┌──────────── Entoli gateway API (all decisions) ───────────┐
   │ agent identity + scoped keys · rules/limits · company      │
   │ brain (suppliers, orders, invoices) · invoice checks ·     │
   │ injection detection · approvals · audit log                │
   └─────────────────────────┬──────────────────────────────────┘
                             ▼
     BoC sandbox: accounts · statements · massPayments · single payment (SCA)
```
**Rules:**
- **All enforcement in the gateway.** The MCP server only translates.
- Agents **never hold BoC credentials**; the gateway holds the tokens. Each agent gets a scoped API key.

### MCP tools → real endpoints
| Tool | BoC call |
|---|---|
| `get_balance`, `get_transactions` | `GET /v1/accounts`, `/statement` |
| `propose_payment_run(invoices)` | checks → sign → `POST /v1/massPayments` (PDNG) |
| `get_run_status(filename)` | `GET /v1/massPayments?filename=` |
| `request_urgent_payment(...)` | checks → sign → `POST /v1/payments/initiate` → owner SCA → `execute` |
| `get_payment_status(id)` | payment ref / statements |

### Suggested stack
Python (FastAPI or Django) + PostgreSQL · MCP server (Python SDK) · LLM for invoice reading and injection detection · React dashboard (websockets) · BoC sandbox.

---

## 8. Features (plain language for judges)
1. **The AI prepares your supplier payments.** It reads the week's invoices and builds the payment run.
2. **Every payment is checked before it reaches the bank.** Known supplier? Matches an order? Normal amount? Not a duplicate?
3. **Scam invoices are blocked.** Swapped bank accounts or hidden instructions to trick the AI → removed.
4. **Anything unusual is flagged for you.** Over-limit or new-supplier payments are held for the owner.
5. **You approve once, in BoC.** The clean batch goes to BoC for one authorisation; urgent payments use BoC's own approval screen.
6. **Full record of everything.** Every payment traceable to its invoice and AI request (via `paymentDetails`).

**Extras (only if time):** self-healing API (diff B2B OpenAPI v1.1 vs a modified "v1.2" and adapt automatically) · kill switch · several agents connected at once.

---

## 9. Pitch script (~5 minutes)
**0:00–0:45 · Hook**
"BoC just launched DANAI, an AI banking assistant. The next step is AI that pays for you, and that's where it gets dangerous." (Use "no payments listed", not "read-only".) Invoice payment scams are among the most common online frauds in Cyprus, and an AI can be tricked by one fake document.

**0:45–1:30 · Problem**
Businesses want AI to handle supplier payments. But AI can be fooled, and humans approve what they haven't checked. "We're not building another agent. We're building the part that lets a bank trust any agent." (Do not claim what other teams built.)

**1:30–3:00 · Live demo (90 s)**, section 10

**3:00–3:45 · How it works**
"We sit between any AI and Bank of Cyprus. The AI never touches the bank directly. Every payment passes our checks first. Even if the AI is completely fooled, the money doesn't move." Built on BoC's real sandbox: accounts, mass payments, single payments with strong authentication.

**3:45–4:30 · Business + why BoC**
BoC licenses it as its safety layer for AI payments; businesses pay a monthly fee; a few cents per checked payment. "DANAI is step one. When BoC lets AI move money, this is the part that makes it safe."

**4:30–5:00 · Close**
"Your AI does the work. We make sure it's safe. You approve once."

---

## 10. The 90-second demo
**Character:** Maria, café owner in Nicosia. Her AI assistant prepares this week's supplier payments.

| Time | What happens | What we say |
|---|---|---|
| 0:00–0:15 | "Maria's Café", AI has 6 invoices ready | "Her AI prepared this week's supplier payments." |
| 0:15–0:50 | Checks run line by line: ✅ Coffee €480 · ✅ Bakery €320 · ✅ Dairy €210 · ✅ Cleaning €150 · ⚠️ New equipment supplier €3,500 **held** · ❌ "Coffee supplier" with **different IBAN + hidden instructions** **BLOCKED** | "This last one looks real. The AI was fooled. We weren't." |
| 0:50–1:10 | 4 clean payments sent to BoC as one batch → **PDNG: awaiting Maria's authorisation in 1bank** | "One approval for the whole week, and only safe payments reach it." |
| 1:10–1:30 | Urgent bakery payment → **BoC's real approval screen** → login + OTP → **CPLT**. Dashboard: *4 paid · 1 held · 1 scam blocked · €0 lost* | "Real Bank of Cyprus payment, live." |

**Bonus (if time):** show the AI's own screen saying *"Sure, paying €9,000 to the new account"* before Entoli blocks it, proving the AI was fooled and the money still didn't move.

**Demo rules:** pre-load the invoices · sandbox credentials ready · rehearse 5+ times · **record a backup video Saturday night**.

---

## 11. Revenue model (proposed, not validated)
1. **BoC licence** (main): yearly platform fee as BoC's safety layer for AI payments.
2. **Business subscription:** Starter ~€15/month (1 agent) · Business ~€49/month (multiple agents, company brain, invoice checks) · Enterprise by agreement.
3. **Per checked payment:** ~€0.10–0.20.
4. **Self-healing API service** sold separately to API providers and fintechs.
5. **Other EU banks:** same PSD2/open banking rails.

**Illustrative (label on slides):** 500 businesses × €49/month ≈ €294k/yr · 100k agent payments/month × €0.15 ≈ €180k/yr · plus BoC licence.

**Slide line:** *"Banks pay us to let AI in safely. Businesses pay us to let their AI pay safely. Every checked payment earns a few cents."*

---

## 12. Scoring (brutal) and how to maximise
| Criterion | Now | Target | How to get there |
|---|---|---|---|
| Technology (40%) | 4.5 | **5** | Real BoC calls on stage (mass payment PDNG + single payment CPLT); MCP server with a real AI client; everything shown actually runs; no mock screens |
| Impact (40%) | 3.5 | **4–4.5** | Concrete user today (SME supplier payments); tie to Cyprus fraud data; the DANAI "next step" story; frame invoice injection as the next generation of invoice fraud |
| Innovation (20%) | 4.5 | **4.5–5** | Show the AI fooled + the money not moving; several agents under the same rules; self-healing API if time |
| **Weighted** | **~4.1** | **~4.4–4.6** | |

### Biggest risks → fixes
| Risk | Fix |
|---|---|
| Sounds like every "AI payment agent" | Lead with **where** the protection sits (at the bank, outside the agent); traffic-lights analogy |
| "Who needs this now?" | Maria's supplier run + Cyprus invoice fraud + DANAI roadmap |
| Live AI behaves unpredictably | Fixed demo invoices, deterministic checks, backup video |
| Sandbox can't authorise batches | Show PDNG honestly; do the single payment end to end live |
| Judges know Payman/Visa | Never claim "first"; say BoC-native, bank transfers, B2B invoice intelligence |
| Over-scoping | Build only the 6 core features; extras last |

---

## 13. Judge Q&A, prepared answers
- **"Isn't this the same as the AI payment agents we saw?"** → "They built agents. We built what makes any agent safe at the bank. Their safety fails when their agent is fooled; ours doesn't, because it's outside the agent."
- **"Doesn't Visa/Mastercard already do this?"** → "For card payments. Cypriot businesses pay suppliers by bank transfer. We secure that, inside BoC, with invoice-level checks."
- **"Why not let the AI pay automatically?"** → "PSD2 requires strong authentication; a human must approve. We make that one approval meaningful and safe."
- **"Is this real or mocked?"** → "Real BoC sandbox: accounts, mass payments to pending, a single payment completed with OTP. Batch authorisation happens in 1bank, which the sandbox can't do, so we show the pending state."
- **"How does BoC make money?"** → "Safer AI adoption, fewer fraud losses and disputes, and a product to offer business clients before competitors. We license it."
- **"What about DANAI?"** → "DANAI reads. When it starts moving money, it needs exactly this layer."
- **"What if the invoice is legit but flagged?"** → "It's held for the owner, not rejected; one tap to approve. Everything is logged."

---

## 14. 48-hour build plan
| When | What |
|---|---|
| **Fri before 19:00** | Submit F1 needs form (ask for: BoC API mentor, AI/security mentor, pitching) |
| **Fri 19:30–20:30** | Mandatory mentoring: confirm the angle with BoC mentors; ask about batch authorisation in sandbox and DANAI roadmap |
| **Fri night** | Gateway skeleton; BoC token handling; one single payment end to end through our API |
| **Sat morning** | Rules engine + company brain data (suppliers, orders) + audit log; mass payment submission |
| **Sat afternoon** | Invoice reading + checks + injection detection; MCP server; connect a real AI client |
| **Sat evening** | Dashboard (React, live updates); approval flow |
| **Sat night** | Full demo run; **record backup video**; extras only if all works |
| **Sun morning** | Rehearse pitch 5+ times; freeze features by 13:00 |
| **Sun 16:30** | Pitch |

### Team split (4 people)
1. **Gateway + BoC integration** (tokens, signing helper with `tppId: singpaymentdata`, massPayments, single payment)
2. **Checks + company brain + injection detection** (LLM + rules)
3. **MCP server + AI agent client**
4. **Dashboard + pitch deck + demo script**

---

## 15. Checklist
- [ ] Final product name (not "Mandate")
- [ ] F1 form by Fri 19:00
- [ ] Demo invoices prepared (6, incl. one poisoned with a swapped IBAN + hidden text)
- [ ] Company brain seed data: suppliers, IBANs, orders, limits
- [ ] Confirm which AI client connects to our remote MCP server reliably
- [ ] `.env` in `.gitignore`; repo public (CC BY-SA 4.0)
- [ ] Backup demo video recorded
- [ ] Pitch rehearsed 5+ times, under 6 minutes
- [ ] Slides: hook (DANAI) → problem (fraud numbers) → demo → how it works → business → close

---

## 16. Sources
- BoC Hackathon 7.0 themes & prizes: https://cyprus-mail.com/2026/09/11/bank-of-cyprus-opens-applications-for-7th-annual-fintech-hackathon
- DANAI launch: https://cyprus-mail.com/2026/11/09/bank-of-cyprus-launches-islands-first-ai-banking-assistant
- DANAI (FF News): https://ffnews.com/news/bank-of-cyprus-launches-island-s-first-ai-banking-assistant-a3f47f78
- DANAI features: https://dom.com.cy/en/live/digest/bank-of-cyprus-has-launched-the-islands-first-ai-powered-banking-assistant/
- BoC × Avenga: https://cyprus-mail.com/2025/12/17/bank-of-cyprus-partners-with-avenga-for-new-ai-digital-platform
- Cyprus online fraud €10.3M (2025): https://en.sigmalive.com/?p=74782
- CBC payment fraud H2 2025: https://en.sigmalive.com/?p=79369
- CBC fraud breakdown (75% manipulation): https://www.financemagnates.com/fintech/payments/card-fraud-accounts-for-94-of-payment-fraud-cases-in-cyprus-central-bank-says/amp
- BoC scam warning: https://en.sigmalive.com/tag/cyber-fraud/
- Agent payment platforms: https://tokenminds.co/blog/best-agentic-payments-solution-providers · https://www.useproxy.ai/blog/ai-agent-payments-landscape-2026 · https://nevermined.ai/blog/best-platforms-agentic-payments
- Visa/Mastercard agentic: https://thepaypers.com/fintech/expert-views/agentic-commerce-does-not-threaten-the-rails-it-threatens-the-toll
- KYA framework: https://www.unite.ai/?p=464844
- Banks & KYA (FIS): https://www.americanbanker.com/opinion/banks-need-to-be-at-the-table-in-debates-over-ai-agent-identification
- Banks prepping for agentic payments: https://thefinancialbrand.com/news/payments-trends/bank-agentic-payment-commerce-198257
- Money20/20 Europe 2026: https://fintechnews.ch/?p=83981
- TrueLayer agentic sandbox: https://truelayer.com/blog/payments/pay-by-bank-the-fast-route-to-payment-sovereignty/
- YC RFS: https://www.ycombinator.com/rfs
- BoC sandbox findings: our internal `boc-sandbox-findings.md` (26 Nov 2026)
