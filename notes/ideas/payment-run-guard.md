# Payment Run Guard: project brief
BoC Fintech Hackathon 7.0 · IDEA Innovation Center, Nicosia · 27–29 Nov 2026
Written 26 Nov 2026. Read with `boc-sandbox-findings.md` (what actually works in the BoC sandbox) and `collecta-narrow.md` (fallback idea).

Labels: **VERIFIED** (we ran it), **DOCUMENTED** (official docs, not run), **PLANNED**, **MOCKED**, **UNVERIFIED** (research claim not checked by us), **ASSUMED**.

## 1. Status and decision
Recommended primary project, **conditional on the sandbox spike** (now passed: single payments and B2B batches work, see findings file). Fallback: Collecta NARROW. Not recommended: the API-change agent (weak evidence of customer need, buyer is not a bank customer, demo needs a simulated change).
The team has not yet formally chosen. Decide Friday morning, ideally after the 19:30 mentoring session. Switching after Saturday noon is not advisable.

## 2. One-liner
**A safety check between an SME's payment file and the bank:** before a batch of supplier or payroll payments goes to BoC, the guard finds changed IBANs, duplicates, invalid accounts and odd amounts, holds the risky ones, verifies them through the supplier contact already on file, and only then sends the batch to BoC for the signatory to authorise.

## 3. Problem and persona
- **Persona:** the finance person or owner of a Cypriot SME that pays several suppliers (or staff) in one go. Buyer/adopter: BoC business banking or Jinius, offering the check to its SME customers.
- **Painful workflow today:** invoices arrive by email, someone retypes IBANs into a payment file, a signatory approves it. A fake "we changed our bank details" email or a typo gets paid.
- **After:** the batch is checked first. Suspicious payments are held with a plain reason; the owner approves only what is verified.
- **Measure to validate (we have not measured this):** minutes to review a batch, and number of bad payments caught in a seeded test.

## 3a. Evidence of need (research, not our own data; check before quoting)
| Claim | Source | Quality / caveat |
|---|---|---|
| US BEC: 21,442 complaints and $2.77bn losses in 2024 | FBI IC3 2024 report, https://www.ic3.gov/AnnualReport/Reports/2024_IC3Report.pdf | Read in full by our researcher. US data, not Cyprus. |
| EU payment fraud about EUR 4.2bn in 2024, up from EUR 3.5bn | Joint EBA-ECB report (Dec 2025), https://www.ecb.europa.eu/press/intro/publications/pdf/ecb.ebaecb202512.en.pdf | Seen via summaries only; not BEC-specific. |
| Cyprus Police warned of rising BEC cases targeting staff who change bank details (21 Apr 2026) | https://cyprus-mail.com/2026/04/21/police-warn-over-surge-in-email-fraud-scams | Read in full; no statistics. |
| Individual Cyprus cases: EUR 93,000 (Apr 2026), EUR 642,000 (Apr 2025) | Cyprus Mail links in the research notes | Headlines/snippets only; anecdotes. |
| Verification of Payee applies to Cyprus PSPs since 9 Oct 2025; it checks payee name vs IBAN; non-consumers can opt out for bulk payments | EU Regulation 2024/886 (EUR-Lex) | Read via a summarising tool; not a verbatim check. We did NOT check what BoC offers on bulk payments. |
Existing products (vendor marketing, unverified): Trustpair, Eftsure (supplier bank-detail verification, enterprise focus). Our differentiation (UNVERIFIED): SME / Cyprus focus, a one-screen batch review, and a call-back workflow. Do not claim "nobody does this".

## 4. Demo (the part judges remember)
1. A batch of 30 supplier payments is uploaded (CSV plus a few invoice PDFs/emails). Synthetic data, disclosed.
2. The guard runs its checks and shows a dashboard: 27 clear, 3 held.
3. The 3 planted problems: (a) a supplier whose IBAN differs from history (invoice-redirect fraud), (b) a duplicate invoice, (c) an inflated amount or invalid account.
4. For (a) the guard sends a verification request to the supplier contact **on file** (not the email on the invoice). The demo shows the confirmation arriving (MOCKED / test mailbox) and the payment releasing.
5. The owner approves; the system creates the B2B batch at BoC (**sandbox, VERIFIED create/status**) and shows the status `PDNG` ("pending signatory authorisation").
6. Show the same bad batch sent straight to the sandbox API: it accepts everything (**VERIFIED**). "The bank API took all of it. The guard is the layer that checks first." Caveat on stage: this is the sandbox; production may validate more.
7. Optional wow: a single supplier payment executed end to end in the sandbox with the approval screen and `CPLT` (**VERIFIED**), then the statement showing the invoice reference.
Memorable moment: three fakes caught and held while the clean ones go through.

## 5. What the system does
**Deterministic checks (rules, no AI):**
- IBAN format and checksum (mod-97, computed locally) and Cyprus length rule.
- IBAN differs from the supplier's stored history.
- Duplicate invoice number, same supplier + amount + date, reused `endToEndId`.
- Amount vs the supplier's historical range; amount zero or negative; round-number outliers.
- Payee name in the file vs name on the invoice.
- Optional open-data checks (UNVERIFIED APIs, test before promising): EU VAT number validity (VIES), EU sanctions list.
**AI (language model), kept narrow:**
- Reads invoice PDFs/emails and extracts supplier, IBAN, amount, invoice number.
- Explains each flag in plain Greek/English. Cannot release a payment and cannot change a rule's verdict.
**Human decisions:** the owner approves held payments; a signatory authorises the batch at the bank (DOCUMENTED).

## 6. Architecture (minimal)
- Frontend: batch review dashboard (held / clear, reasons, timeline, audit log).
- Backend: ingestion, rules engine, supplier history store (SQLite/Postgres), verification step (email/test mailbox), BoC client.
- BoC client: token (client credentials), signing helper (**needs header `tppId: singpaymentdata`**), `POST/GET /v1/massPayments`, single payments, statements. All VERIFIED in the findings file.
- AI: one extraction call and one explanation call per item; deterministic fallback if the model fails.
- Everything logged: who approved what, when, and why a payment was held.

## 7. Dependencies and status
| Dependency | Status |
|---|---|
| BoC token, subscription, accounts, statements | VERIFIED |
| Single payment with approval and `CPLT` | VERIFIED (needs a human login + OTP 123456 for each payment) |
| B2B batch create and status (`PDNG`) | VERIFIED |
| Batch authorisation (`AUTH`/`CPLT`) | UNVERIFIED (could not authorise in the sandbox) |
| Invalid-payment handling at the bank | VERIFIED sandbox accepts bad data; production unknown |
| Jinius integration | UNVERIFIED (no public API page found) |
| VIES / sanctions APIs | UNVERIFIED |
| Verification messaging (email) | PLANNED, test mailbox, MOCKED if needed |
| Supplier data, invoices | SYNTHETIC |

## 8. Scope
**Must have:** upload batch, extract fields, full rule set, held/clear dashboard, supplier verification step (mock acceptable if disclosed), create B2B batch at BoC, status view, audit log, bad-batch comparison.
**Nice to have:** single payment through the approval screen, VIES/sanctions checks, payroll (`groupPayments`), Greek/English explanations.
**Cut:** lending, financing, AI "fraud scoring" black boxes, mobile app, real email sending to real people, real supplier data.

## 9. Scoring (advisory; official rubric 40/40/20; no scoring anchors published)
| Criterion | Weight | Estimate if built as planned | What judges see |
|---|---|---|---|
| A Technology/Integration | 40% | 3.5–4 | Live sandbox payments and batches, rule engine, AI extraction |
| B Impact/Business | 40% | 3.5–4 | Named adopter (BoC/Jinius), evidence of need, measured demo; business value is not validated by users |
| C Innovation | 20% | 3.5 | Hold-and-verify workflow; fraud is a popular topic, so the workflow is the difference |
S = 0.40A + 0.40B + 0.20C ≈ 3.7 / 5 (about 74%). Conversion, not a win probability; confidence low. Higher scores need a finished flow, at least two extra real integrations, and one real validation conversation.

## 10. Plan (5 people, Fri 21:00 to Sun 15:30)
| When | Goal |
|---|---|
| Fri before 19:00 | Submit F1 (ask for bocAPI help, Jinius API access, pitching). Share findings file with the team. |
| Fri 19:30 mentoring | Ask the questions in section 12. |
| Fri night | Repo skeleton (public, CC BY-SA 4.0), BoC client module, rules engine core, seed data. |
| Sat morning | Extraction + explanations, dashboard v1, batch creation at BoC. |
| Sat 13:00 workshop | Pitching workshop. |
| Sat 20:00 | **Integration checkpoint:** upload, check, hold, release, create batch, view status, working end to end. |
| Sun 12:00 | **Feature freeze.** |
| Sun 12:00–14:00 | README, deck (4–5 slides), canvas, mockups, backup video. Submit F2 before 15:00. |
| Sun 15:30 | **Stop coding.** Rehearse 3+ times before the 16:30 pitches. |
Roles suggestion: (1) BoC client + batches, (2) rules + data model, (3) AI extraction/explanations, (4) dashboard, (5) pitch, README, canvas, video, validation calls.
**Kill/cut triggers:** extraction unreliable by Saturday noon, switch to structured CSV/JSON input and keep AI only for explanations. VIES/sanctions not callable by Saturday noon, drop them. Anything blocking the main flow at the Saturday 20:00 checkpoint is cut.

## 11. Validation (cheap, real)
Talk to 3–5 accountants or SME finance people: how do they check supplier bank details today, have they seen a changed-IBAN request, would they hold a payment for call-back verification, who would pay for this? Record real answers only. Do not invent survey numbers.

## 12. Mentor questions
1. (Bank/API) Can a B2B batch in the sandbox be authorised so it reaches `AUTH`/`CPLT`, or is `PDNG` the end of the demo?
2. (Bank/business) What does BoC check today on bulk or batch payments (payee verification, duplicates)? Where would a pre-payment guard fit: 1Bank business, B2B APIs, Jinius?
3. (Jinius) What does the Jinius integration environment expose; can invoices or remittance files be read through an API?
4. (Business) Is a call-back verification step realistic for an SME, and who is the buyer?
5. (Product/compliance) Is a clearly labelled simulated supplier-verification step acceptable in the demo?

## 13. Hard judge questions (answer outlines)
1. *Doesn't Verification of Payee already do this?* It checks the payee name against the IBAN and business users can opt out for bulk payments; it does not detect a changed supplier IBAN, duplicates or odd amounts (source: EU Regulation 2024/886, from a summary; check). We have not checked what BoC offers on bulk payments.
2. *What about Trustpair/Eftsure?* Enterprise tools; we have not compared pricing or Cyprus availability. Our angle is SME, one-screen review and the call-back workflow.
3. *Does the bank really accept bad payments?* In the sandbox, yes (we tested); production may validate more. We claim only what we saw.
4. *Is the AI deciding?* No. Rules decide; the model reads documents and explains.
5. *False positives?* Held items go to the owner; thresholds are configurable; we show the count and reasons.
6. *Is supplier verification real?* Mocked / test mailbox in the demo. Disclose.
7. *How do you know SMEs want it?* Our validation calls (state exactly what we have) plus public evidence of invoice fraud (section 3a). No Cyprus-wide statistics.
8. *Who pays and how?* Hypothesis: BoC or Jinius licenses it to SME customers, or a small per-batch fee. Not validated.
9. *GDPR and data?* Supplier names/IBANs are sensitive business data; minimise, log access, synthetic data in the demo.
10. *What is real and what is mocked?* Show the labelled list (section 14).

## 14. Real vs mocked (say this on stage)
- **Sandbox / real calls:** BoC token, accounts, statements, single payment with approval, B2B batch creation and status.
- **Our own code:** rules engine, dashboard, audit log.
- **Synthetic:** suppliers, invoices, payment history.
- **Mocked / planned:** supplier verification messages (test mailbox), batch authorisation by a bank signatory, Jinius, VIES/sanctions (if not tested).

## 15. Pitch (5–6 min; Open Day deck says 4–5 TBC; rehearse 4.5)
Problem + a Cyprus fraud example (30 s) → demo with the three planted fakes and the bank-accepts-everything moment (3 min) → how it works and guardrails (45 s) → adopter and business model (60 s) → real vs mocked, next step (30 s). 4–5 slides, plus README, mockups, canvas on GitHub (public, CC BY-SA 4.0).

## 16. Open items
- Confirm pitch length and venue with organisers (guide and Open Day deck say IDEA Innovation Center).
- Pre-existing code: none planned; do not reuse proprietary code. Make sure nothing comes from coursework (Terms section 6).
- Each member must be registered individually; send GitHub usernames to organisers.
