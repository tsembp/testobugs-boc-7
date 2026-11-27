# Collecta (NARROW version): team brief
BoC Fintech Hackathon 7.0 · IDEA Innovation Center, Nicosia · 27–29 Nov 2026
Written 26 Nov 2026. Supersedes the scope in `collecta-context.md` (that file = old full idea).

> **UPDATE (26 Nov, late):** BoC sandbox spike done, see `boc-sandbox-findings.md`. Result: tokens, accounts, statements, single payments (with bank approval screen) and B2B batch payments all work; `paymentDetails` appears as the statement description (reference matching works); there is **no payment-link API** and every single payment needs a human login + OTP, so Collecta cannot pay autonomously (our pay page must start a payment and redirect to the bank). Research since this file was written also found that BoC already sells factoring and collection (BoC Factors) and that Chaser/Upflow already chase invoices with payment plans, so Collecta's difference is narrow.
> **Current recommendation:** **Payment Run Guard** (`payment-run-guard.md`) is the primary candidate; this Collecta NARROW plan is the **fallback**. The team has not formally chosen yet. Decide Friday after the 19:30 mentoring session.

Status labels used below: **VERIFIED** (we ran it), **DOCUMENTED** (read in official docs, not tested), **ASSUMED**, **MOCKED**, **UNVERIFIED** (claim from our own research, not checked).

---

## 1. Decision
**NARROW.** Keep: overdue invoice → agent → payment plan → BoC sandbox payment → reconciliation → owner approval.
**Cut:** BoC financing / instalment lending (no lending API exists in any source; show as one roadmap slide only), invoice photo capture, late-payer prediction, cash-gap alerts, WhatsApp-specific work.
Objective: main prize. Jinius prize only if Friday mentoring reveals a real, accessible API.

Reasoning in one paragraph: criterion A (technology/integration) is 40% and last year's 3rd place was frontend-only, so a working backend with a real sandbox payment is our biggest upside. Financing has no API behind it and would be a mock, which adds risk and does not raise the score. Chaser and Upflow already chase invoices and offer payment plans, so our edge is narrow (see §7), which is another reason to execute the core flawlessly instead of adding features.

## 2. The idea
**One line:** An assistant that chases a late invoice, agrees a payment plan within limits the owner set, takes the payment through the BoC sandbox, and matches it to the invoice.

**Persona:** Cypriot B2B SME owner (builder, supplier, agency) invoicing on 30–90 day terms who does not want to chase customers by hand or upset them.

**Before:** owner remembers to chase, writes awkward messages, negotiates ad hoc, checks the bank app to see who paid.
**After:** agent chases in the owner's chosen tone, handles plan requests within limits, owner approves exceptions with one tap, payments are matched automatically.

**Not for:** shops/cafés paid at the till.

## 3. Demo flow (the only flow that matters)
1. Seeded invoice goes overdue (EUR 5,000, hotel customer).
2. Agent sends reminder with a pay link (tone set by owner; VIP clients get polite only).
3. Customer replies: "can I pay half now?"
4. Agent checks the request against owner limits (max instalments, min first payment, max days). Inside limits → offers plan. Outside → asks owner.
5. Customer pays EUR 2,500 via BoC sandbox.
6. System matches payment to invoice, shows remaining EUR 2,500 and the next scheduled amount.
7. Owner gets one message: "Collected 2,500. Remaining 2,500 due on X. OK?" → approve/decline.
8. **Failure case:** customer disputes the invoice → chasing pauses, owner notified, audit log entry.

Show the agent's reasoning on screen ("request within limits → plan offered → validated by rules").

## 4. Who decides what
| Action | Decided by |
|---|---|
| Overdue detection, late-charge math, plan arithmetic, exact-reference matches | **Deterministic code** |
| Writing messages (Greek/English), reading customer replies, proposing a plan | **LLM** |
| Validating any plan the LLM proposes (limits, totals) | **Rules** (LLM cannot override) |
| Outside limits, disputes, ambiguous/fuzzy matches, VIP clients, any legal-interest threat | **Owner approval** |

Edge cases:
- **Dispute:** pause all chasing, flag, log.
- **Partial payment:** reduce balance, keep schedule.
- **Mistaken match:** confidence threshold, reversible by owner, audit log.
- **Customer cannot pay:** offer owner-approved plan options only; no automatic escalation.

## 5. Technical evidence table
**Verified on 26 Nov 2026 (sandbox):** client-credentials token (200); subscription + consent flow (login 999999/112233, OTP 123456); accounts list (client token + `subscriptionId` header; user token gives 403); statements; single payment via sign (header `tppId: singpaymentdata`), initiate, approval screen, execute (`CPLT`, `refNumber`); statement shows our `paymentDetails` text as `description` on both accounts (payer DEBIT, payee CREDIT); B2B mass payment create/status (`PDNG`); sandbox accepts invalid payments in a batch. Full detail and request shapes: `boc-sandbox-findings.md`.
**Implications for Collecta:** reference-based matching is feasible (put the invoice number in `paymentDetails`); the "pay link" is our own page that initiates a payment and redirects to the bank approval screen; partial payments are just separate payments we reconcile ourselves; payments cannot be made by the agent, only by a human payer. Still UNVERIFIED: Jinius, messaging channel, any lending (none exists in any source).
**The table below is the original pre-test plan; the "Access" column is now outdated where it says "Unverified" for payments, statements and references (see above).**
| Capability | Documentation | Access | Test performed | Observed result | Uncertainty | Fallback |
|---|---|---|---|---|---|---|
| Sandbox payment initiation + payer authorisation | Spec lists Payments (`sandbox.bankofcyprus.com/psd2payments`), `/b2bpayments`, OAuth2 (`/oauth2`); no flow detail in spec | Unverified; needs developer-portal registration | none yet | | SCA/consent flow unknown; prod needs eIDAS certs, sandbox may relax | Mock approval step, disclose |
| Reusable pay link | Not documented | Assume must be built | none | | Our own page that starts a sandbox payment | Own pay page |
| Transactions + payment reference | Accounts API named; reference field not documented | Unverified | none | | Reference may not be returned | Match on amount/date/name, ask owner when unsure |
| Partial payments | Not documented | Unverified | none | | | Our own ledger for balances |
| Jinius | Support page shows invoice approval/pay in app and remittance by ERP file; no public API found; Technical Guide page returned 403 | Unverified | none | | Only API named is 1bank B2B, which needs an in-person form with a BoC officer | Create invoices in Collecta; drop Jinius prize |
| Financing | No endpoint in any source | n/a | n/a | | | Roadmap slide only |
| Messaging | Our choice | Need test-mode channel | none | | Real WhatsApp Business needs approval | Email / simulated inbox |

**First reads tonight:**
- BoC portal guide PDF: https://developer.bankofcyprus.com/system/files/2024-09/BoC%20APIC%20Portals%20Documentation.pdf
- Register to API store: https://developer.bankofcyprus.com/docs/how-to-register-to-api-store
- Sandbox login: http://sandbox.bankofcyprus.com/user/login
- Jinius support: https://business.jinius.com.cy/support/

**Kill / scope-cut triggers:** no payment reference visible by Sat 12:00 → drop reference-based matching, use amount/date + owner confirmation. Sandbox payment not working by Sat 20:00 → mock the payment and say so openly.

## 6. Official rules and scoring (read directly from official sources)
- **Rubric (Evaluation Guide v1.0):** A Technology/Integration 40%, B Impact/Business model 40%, C Innovation 20%; each 1–5; no scoring anchors published. S = 0.40A + 0.40B + 0.20C, out of 5. "Excellent B requires alignment with A": do not claim business impact the demo does not show.
- **Terms v2.0 §9** also lists (unweighted): technical soundness, production feasibility, commercial potential, visualisation of data, value chain, complementarity, integration with social media and open APIs. Discuss qualitatively; there is no official weighting.
- **Licence:** code, mockups, designs made during the hackathon must be public under CC BY-SA 4.0. Do not build on proprietary code.
- **Educational restriction (Terms §6):** solutions based on work submitted in an educational programme are not allowed. Make sure none of Collecta comes from coursework; ask organisers if unsure.
- **Existing code:** terms have no explicit rule; spec says teams with an existing app publish only the hackathon extension.
- **Team:** 1–6, 18+, in person, each registers individually.
- **Deliverables:** GitHub repo (code, README + sample data, mockups, business model canvas, 4–5 slide deck). Send GitHub usernames to organisers for the org invite.
- **Pitch length:** Guide says 5–6 min; Open Day deck says 4–5 (TBC). Rehearse for 4.5; ask organisers.
- **Prizes:** 1st EUR 7,000 · 2nd 4,000 · 3rd 2,000 · Best use of Jinius APIs 2,000 · Best Smart City idea 1,000.

## 7. Competitors (homepage-level only; features not verified in depth)
- **Chaser (UK):** automated email/SMS chasers, AI email generator, payment plans, payment portal. Overlaps heavily with our agent.
- **Upflow (FR):** automated dunning with autonomy levels, payment matching, payer portal; financing "coming soon". Overlaps heavily.
- **Cybooks (CY):** accounting; card pay link on invoices, automatic bank matching; no invoice reminders seen on homepage (check the trial).
- **BoC/Jinius:** Jinius has invoice approval/payment and remittance by ERP file; no collections/chasing seen. Not a deep check.

Our honest difference: pay-by-bank through BoC rails, hard owner-set limits the agent cannot exceed, Cyprus-specific rules (late-payment law, UNVERIFIED), and a clear audit trail. Do not claim "nobody does this". Expect Innovation ≈ 3/5.

## 8. Business model (proposed, not validated)
Most credible: a licence/subscription sold to the bank or Jinius to offer inside business banking. A per-payment fee is speculative.
- The old "card costs EUR 30 vs us EUR 0.40" slide is **not a fair comparison** (different payers, different rails, and our fee sits on top of bank costs). Do not use it as-is.
- In production, initiating payments for third parties may need payment-institution authorisation. UNVERIFIED; ask a mentor.
- Late charges (statutory interest + EUR 40, Law 123(I)/2012) are UNVERIFIED; check the current rate before showing numbers.
- Statistics in `collecta-context.md` (54% late payment in Cyprus, sample of 95 companies, etc.) are UNVERIFIED research claims; say "about half" only if you can cite the source.
- No survey, quotes, partnerships or revenue exist yet. Do not invent any.

## 9. Scores (advisory, my estimates, low confidence)
| | Weight | Narrowed MVP, if built | Why |
|---|---|---|---|
| A Tech/Integration | 40% | 3.5–4 | Live sandbox payment + reconciliation + guarded agent |
| B Impact/Business | 40% | 3.5 | Real pain, plausible BoC adopter, not validated |
| C Innovation | 20% | 3 | Competitors already chase and offer plans |
| S | | ≈ 3.5–3.7 (70–74%) | Score conversion, not a win probability |
Current readiness: nothing built, so implementation cannot be graded.

## 10. Team plan (5 people; adjust to skills)
Roles: (1) backend + bocAPI, (2) agent + guardrails, (3) reconciliation engine, (4) frontend (owner view, pay page, reasoning trace), (5) pitch/README/canvas/video/validation calls. Agree one API contract early so AI-generated parts fit together.

| When | Goal |
|---|---|
| **Thu 26 Nov night** | Read BoC docs, register, try one sandbox payment, check for payment reference |
| **Fri 27 by 19:00** | Submit F1 form: ask for bocAPI help, Jinius API, pitching |
| Fri 19:30–20:30 | Mandatory mentoring (questions below) |
| Fri night – Sat noon | Seed data, overdue engine, late-charge + plan logic, agent with guardrails |
| Sat 13:00–14:00 | Pitching workshop |
| Sat afternoon | Pay page + sandbox payment, then reconciliation. **Integration checkpoint Sat 20:00** |
| Sun morning | Owner approval UI, edge cases. **Feature freeze Sun 12:00** |
| Sun 12:00–14:00 | README, deck, canvas, backup video; submit F2 (window 14:00–15:00) |
| Sun 15:30 | **Stop coding** |
| Sun 16:30–19:30 | Pitches (order on Slack). Rehearse ≥3 times before |

Validation (cheap): talk to 3–5 SME owners/accountants: how do you chase today, what would you refuse to automate, would you let software contact customers? Record real answers only.

## 11. Questions for mentors (Fri 19:30)
1. (Tech) Does the sandbox return a payment reference/remittance text in account transactions?
2. (Tech) Can we create a payment link, or must the payer authorise through a redirect? How does sandbox approval work?
3. (Jinius) Is there an invoice or remittance API we can call from a hackathon app?
4. (Business) Where would a bank adopt this: business banking, Jinius, or elsewhere?
5. (Product) Is a clearly labelled simulated component acceptable in the demo?

## 12. Hard judge questions (answer outlines)
1. Isn't this Chaser/Upflow/Cybooks? → name what each does, then our differences (§7); don't overclaim.
2. Are the pay links real? → state what is sandbox and what is our own page.
3. What stops the AI promising something wrong? → rules validate every plan; owner approves anything outside limits.
4. How do you know SMEs want this? → say exactly what we validated and what we did not.
5. GDPR/consent? → contact data minimised, opt-out, audit log; production authorisation is a separate step.
6. What if matching is wrong? → threshold, reversible, owner confirms.
7. Why would BoC adopt it? → hypothesis, not validated.
8. Is the cost comparison fair? → admit it wasn't; show the corrected one.
9. What is real vs mocked? → show the labelled list on a slide.
10. After the weekend? → one validated next step.

## 13. Pitch (4.5–6 min, 4–5 slides)
Problem + a real quote (30 s) → live demo incl. dispute failure case (3 min) → how it works + guardrails (45 s) → business model + why BoC (60 s) → real vs mocked, next steps (30 s).
Use the label **Live / Sandbox / Synthetic / Mocked / Planned** on every component. Never present mocked parts as working.

## 14. Open items to confirm with organisers
- Final pitch length (4–5 vs 5–6 min) and exact venue (Open Day deck and Guide say IDEA Innovation Center; the Crowdpolicy article was not readable by us).
- Pre-existing code and educational-restriction clarification, if relevant.
- Terms §6 contradicts itself on employee eligibility (not our issue, but note it).
- Terms say no appeal against jury decisions.

## 15. Not yet known
Team skills/hours, any existing code, tested API access, user evidence, messaging channel. Update this file as they are resolved.

Sources: Evaluation Guide, Terms v2.0, Agenda, Technical Specifications (first ~39k of ~58k characters read verbatim), Open Day PDF, IBM PDF (watsonx Orchestrate / Bob offered; optional, adopt only if useful), Smart Nicosia PDF (hardware overview, no credentials), Jinius support page, BoC developer portal (overview pages), competitor homepages. Not read: Crowdpolicy article (403), Jinius help centre (403), BoC guide PDF.
