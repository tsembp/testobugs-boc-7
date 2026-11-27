# Collecta — Full Project Context
**BoC Fintech Hackathon 7.0 · Nicosia · 27–29 November 2026**
*Last updated: 26 Nov 2026*

---

## 1. The idea in one line
**An AI agent that chases late invoices for Cypriot B2B SMEs, negotiates payment plans, and gets them paid through Bank of Cyprus. If the customer can't pay, BoC finances it in instalments so the SME gets 100% today.**

Pitch line: *"Accounting software tells you who owes you money. Collecta goes and gets it."*

Category: **Accounts receivable automation / collections** (not accounting).

---

## 2. Who it's for
**B2B SMEs**: businesses that do the work first and invoice later (30–90 day terms).
- Builders, electricians, renovation companies (invoice hotels and developers)
- Food and drink suppliers (invoice cafés, restaurants, supermarkets)
- Cleaning, security and maintenance firms
- Agencies, IT freelancers, consultants
- Suppliers to government bodies

**Not for:** shops, cafés and salons paid at the till.

---

## 3. The problem: numbers

### Cyprus
| Stat | Source |
|---|---|
| **54%** of Cypriot businesses had late-payment problems in 2024 (EU average 52%) | EU Payment Observatory Annual Report 2025 (ECB/EC SAFE survey) |
| **+12 points** in one year (42% → 54%); series 2019–2024: 51, 52, 64, 64, 42, 54% | Same |
| **39%** say it affects paying their own suppliers | Same |
| **31%** say it affects investment or hiring | Same |
| **25%** say it affects day-to-day operations | Same |
| **9%** say it affected loan repayments or required extra financing (2nd lowest in EU) | Same |
| **17%** of Cyprus government invoices are paid late | Same (Cyprus Ministry of Industry & Technology data) |
| **42 days**: average government payment time (legal limit is normally 30) | Same |
| **2%** of government invoices take 181 days to 5 years | Same |
| **125,152** businesses in Cyprus (2023), ~95% with fewer than 10 employees | CYSTAT Business Register (via Cyprus Mail); size split from 2020 PIO release |

⚠️ **Caveat:** the Cyprus SAFE sample is only **95 companies**, so results swing year to year. On stage, say **"about half"** and back it with EU data and our own survey.

### Europe (larger samples, more solid)
| Stat | Source |
|---|---|
| **52%** of EU businesses affected in 2024 (47% in 2023) | EU Payment Observatory 2025 |
| **60.3 days** average B2B payment period; **69.8 days** government-to-business | EU Payment Observatory 2025 summary |
| Agreed terms average 43 days, but invoices are paid **+20 days** past due (gap widened from 16) | Intrum European Payment Report 2026 (8,385 businesses, 20 countries) |
| **1 in 4** EU bankruptcies are caused by late payments | European Commission |
| **€275bn/year** spent chasing late payments | Euronews (in partnership with the European Commission, 2023) |

### The law (what Collecta can charge on behalf of the SME)
- **Cyprus Law 123(I)/2012** on combating late payment (implements EU Directive 2011/7/EU)
- Applies to **B2B** and **business-to-public-authority** invoices, not consumers
- **Statutory interest = ECB reference rate + 8 points** (~10%/year; Malta's rate from 1 July 2026 is 10.40%, so check the exact Cyprus figure)
- **€40 fixed compensation** per late invoice, plus reasonable recovery costs
- Interest is due automatically from the day after the due date; no reminder needed
- Default term 30 days if none agreed; B2B terms over 60 days valid only if expressly agreed and not grossly unfair
- Example: €5,000 invoice paid 60 days late → ~€85 interest + €40 = **~€125**

---

## 4. How it works (example story)
1. **1 March:** Nikos (builder) invoices Hotel Aphrodite €5,000, due 31 March. The invoice has a BoC pay-by-bank link and QR code.
2. **1 April:** unpaid. The agent sends a friendly WhatsApp/email with the pay link.
3. **8 April:** no reply. A firmer message: statutory interest and the €40 now apply.
4. **10 April:** the hotel replies: "Can we pay half now?" The agent negotiates within Nikos's limits and offers **BoC instalments**.
5. The hotel pays €2,500 through BoC. Collecta **matches the payment** to the invoice automatically.
6. Nikos gets one message: *"Collected €2,500. BoC can pay you the remaining €2,500 today; the hotel repays BoC in instalments. Accept?"* → one tap.

---

## 5. Features

### Core (build these)
1. **Pay-by-bank link + QR:** BoC payment initiation; QR also works on paper invoices
2. **AI reminders:** the agent chases by WhatsApp/SMS/email, Greek or English, escalating tone
3. **Tone control + VIP clients:** friendly/neutral/firm; important clients only get polite reminders (answers "I don't want to upset my client")
4. **AI negotiation:** payment plans within owner-set limits; anything outside goes to the owner
5. **BoC instalments (B2B "buy now, pay later"):** the late payer pays BoC over time, the SME gets 100% today
6. **Late charges:** statutory interest + €40 calculated automatically
7. **AI payment matching:** exact reference match, then fallback on amount, name (fuzzy), date, partial payments, one-to-many; asks the owner when unsure
8. **One-tap owner updates:** no dashboard needed

### Extras (only if time allows)
9. Invoice photo capture (AI reads paper invoices)
10. Late-payer prediction ("usually pays 34 days late")
11. Cash-gap alerts ("€1,800 short for wages Friday")

### Paper-invoice SMEs
Snap a photo, or create the invoice in-app and print it; the QR code on the paper invoice opens the pay link; the agent still chases by SMS/WhatsApp; the QR carries the reference, so matching still works.

---

## 6. Feasibility with the BoC sandbox

| Feature | Sandbox? | How |
|---|---|---|
| Pay-by-bank link + QR | ✅ | BoC payment initiation API; QR generated by our code |
| AI reminders / negotiation | ✅ (not BoC) | LLM + messaging provider test mode (CPaaS experience helps) |
| Tone control / VIP | ✅ | Our settings + prompt |
| **BoC instalments** | ⚠️ **Simulate** | No public lending API seen. Mock financing service → real sandbox payment of 100% to the supplier |
| Late charges | ✅ | Our calculation |
| Payment matching | ✅ mostly | BoC account transactions API. ⚠️ Confirm whether the payment reference is returned |
| Prediction / cash-gap | ⚠️ | Works on seeded fake data |
| Jinius invoices | ❓ | No public docs. Ask mentors; fallback = create invoices in Collecta |

**Real:** BoC sandbox payments and accounts, AI agent, negotiation, matching, late charges.
**Simulated:** BoC instalment financing, customer history, and Jinius if its API isn't available. **Say this openly on stage.**

---

## 7. Business model (proposed, not validated)

### What getting paid costs today (€2,000 invoice)
| Method | Cost | Paid by |
|---|---|---|
| Card (Stripe, Cyprus) | 1.5% + €0.25 = **€30.25** | Supplier |
| Manual SEPA transfer via BoC 1bank | ~€6 (older table: €3 up to €1k, €6 for €1,001–50k; check the current 2026 list) | Payer |
| Pay-by-bank (NL iDEAL reference) | €0.06–€0.35 flat | Supplier |

### Our revenue streams
1. **Per-payment fee:** ~€0.30–€0.50 per payment collected through Collecta (or 0.3% capped at €3). Earns on **every** payment, late or not.
2. **Pro subscription:** ~€25–29/month for the AI agent, negotiation, late charges, alerts.
3. **Share of BoC financing fees:** paid by BoC when instalments or advances go through Collecta.
4. **BoC licence (strongest long-term):** BoC offers Collecta inside business banking or Jinius and pays a yearly licence (B2B2B).
5. *(Optional)* Success fee: small % of recovered late charges.

### Example numbers (illustrative, label on slides)
- 100 invoices/month × €0.40 = €40/month per business
- 1,000 businesses → ~€480k/year from payment fees alone
- 1% of Cypriot businesses (~1,250) × €30/month ≈ €450k/year

### Slide version
> Card payments cost €30 on a €2,000 invoice. Collecta costs 40 cents, and the money lands directly in your BoC account.

---

## 8. Competitors
| Competitor | What they do | Our difference |
|---|---|---|
| **Cybooks** (Cyprus) | Accounting: VAT, invoicing with card pay link, bank reconciliation (BoC listed), cash-flow plan, payroll. €29–67/month. Homepage mentions no reminders, collections or financing. | They **record** that an invoice is unpaid; we **get it paid** (agent, negotiation, legal charges, pay-by-bank, BoC financing). Could integrate with them. *Check their free trial for hidden reminder features.* |
| Chaser (UK), Upflow (FR) | International invoice-chasing / AR tools (not verified in detail) | Cyprus law built in, BoC/Jinius integration, BoC instalment financing |
| Past BoC winners | Labs.cy (2025, SME insights on Jinius), MAD (2023 Jinius prize, freelancer invoicing) | We're an agent that **acts** (collects money), not insights or invoicing |

Note: Cybooks charging €29–67/month **validates** that Cypriot SMEs pay for this kind of software.

---

## 9. Brutal scoring (judging criteria)

| Criterion | Weight | Now | With fixes |
|---|---|---|---|
| Technology / Integration | 40% | 3.5 | 4.5 |
| Impact / Business model | 40% | 3.0 | 4.0 |
| Innovation | 20% | 2.5 | 3.5–4 |
| **Weighted total** | | **3.1 / 5** | **~4.0–4.2 / 5** |

### Weaknesses now
- Jinius API unconfirmed
- An LLM sending messages alone isn't impressive in 2026
- Thin Cyprus data (sample of 95)
- Only 9% sought extra financing, which weakens a supplier-side financing story
- Cybooks overlap on matching and cash flow
- SMEs fear upsetting big clients
- Invoice-chasing exists internationally
- Risk of a half-built demo with too many features

---

## 10. How to raise the score

### Impact (biggest gain)
1. **Own survey before Friday:** 5-question Google Form to 20–30 Cypriot SMEs (average days to get paid, % paid late, has a late payment stopped wages or supplier payments, would you pay €X/month). Plus **3–5 real quotes**.
2. **Tone control + VIP mode** to answer the relationship objection.
3. **Flip financing to the payer:** BoC instalments for the late customer, so the supplier gets 100% today. Fixes the 9% problem.
4. **Prepared answers** (section 11).

### Technology
5. Build **only the core**, flawless: pay link → agent → negotiation → matching → BoC payment/instalments.
6. Confirm the APIs Friday evening (Jinius invoices; BoC payment reference field; any lending mock).
7. Preloaded data, 5+ rehearsals, **backup video** recorded Saturday night.

### Innovation
8. **Live judge negotiation** as the centrepiece: a judge plays the late payer on their own phone, negotiates, picks BoC instalments, pays; the money appears on screen.
9. **Show the AI's reasoning** on screen ("cash tight → offer 3 instalments → within limits → approved").

---

## 11. Judge Q&A, prepared answers
- **"Isn't this Cybooks?"** → *Cybooks is accounting: it records the unpaid invoice. We're collections: we get it paid, and if not, BoC funds it. We could plug into Cybooks.*
- **"Won't customers just ignore the messages?"** → *Some will. We make paying effortless (one tap), make ignoring it costly (legal interest + €40, rising), and if they still don't pay, the supplier gets cash from BoC anyway.*
- **"What if late payments stop? Do you lose revenue?"** → *Late payment has persisted in the EU since the 2011 law, and 52% of firms were still affected in 2024. Our revenue is per payment and per invoice, not per late payment. If customers start paying on time, that's our product working, and why they stay.*
- **"Why would someone without late payments pay?"** → *They don't need to; we target the ~half who have the problem. And the per-payment fee earns on every invoice anyway.*
- **"Your Cyprus data is a sample of 95."** → *Correct. That's why we also use EU data on thousands of firms, and we surveyed X Cypriot businesses ourselves.*
- **"Isn't chasing clients bad for relationships?"** → *Tone control and VIP mode: the owner decides how firm the agent is; important clients only get polite reminders.*
- **"Is the financing real?"** → *Simulated in the demo; BoC makes the real credit decision. The payment flow itself is real sandbox.*
- **"How do you make money?"** → *A per-payment fee (cents, vs ~€30 for a card), a Pro subscription for the agent, and a share of BoC financing fees. Long term, a BoC licence.*

---

## 12. Positioning and trends to mention
- **Agentic AI** was a key theme at Money20/20 Europe 2026.
- **YC Winter 2027 "The $15-an-Hour Expert"** asks for AI that lets non-specialists handle work like **billing** and claims. Collecta is that for collections.
- **Pay-by-bank** is rewarded (Brite Payments, Best Open Banking Initiative, Europe FinTech Awards 2026).
- **Scale:** Cyprus first with BoC + Jinius, then the EU (same late-payment law, same SEPA rails).

Pitch framing:
> *"Late payments hit half of Europe's businesses and cause 1 in 4 bankruptcies. Cyprus is right there at 54%; even the government pays 1 in 6 invoices late. We start here with BoC and Jinius, then scale across the EU, where the same law and payment rails apply."*

---

## 13. Pitch structure (5–6 min)
1. **Problem (30s):** a real Cypriot quote + 54% / 1 in 4 bankruptcies
2. **Live demo (2.5 min):** invoice → overdue → agent → judge negotiates → BoC instalments → payment matched → owner one-tap
3. **Under the hood (30s):** BoC APIs, AI agent with guardrails, matching, Cyprus Law 123(I)/2012
4. **Business model (1 min):** per-payment fee vs card cost, Pro, BoC share, BoC licence
5. **Why BoC (30s):** new SME and B2B lending channel, more payments through BoC, Jinius integration
6. **Close:** *"Accounting software tells you who owes you money. Collecta goes and gets it."*

Prizes to target: **1st place (€7,000)** + **Jinius award (€2,000)**.

---

## 14. Checklist

### Before Friday
- [ ] Lock the idea + split roles (agent/backend · BoC + Jinius integration · frontend · pitch)
- [ ] Register on the BoC developer portal; test one payment end to end (token → initiate → approve → status)
- [ ] Check whether account transactions return the payment reference
- [ ] Send the SME survey (target 20–30 responses) + get 3–5 quotes
- [ ] Sign up for a Cybooks trial to check for reminder features
- [ ] Check the current BoC 2026 SEPA fee for business 1bank
- [ ] Check the current Cyprus statutory interest rate
- [ ] Verify CYSTAT for a 2024 business register figure

### Friday 27 Nov
- [ ] Submit the F1 needs form by **19:00** (ask for: Jinius API, BoC lending/APIs, pitching)
- [ ] 19:30–20:30 mandatory mentoring: confirm Jinius invoice API, BoC payment reference field, any lending mock

### Saturday
- [ ] Build the core features in order: pay link → agent → negotiation → matching → late charges → owner updates → instalments
- [ ] Record the backup demo video at night

### Sunday 29 Nov
- [ ] Morning: rehearse 5+ times, freeze features
- [ ] 16:30–19:30 final presentations (5–6 min per team), IDEA Innovation Center

---

## 15. Open questions
1. What does the Jinius API actually expose?
2. Does the BoC transactions API return the payment reference text?
3. Is there any BoC lending/loan endpoint (even a mock) in the sandbox?
4. Exact current Cyprus statutory late-payment interest rate?
5. Does Cybooks have reminders inside the product?
6. Will BoC charge for API-initiated payments?

---

## 16. Sources
- EU Payment Observatory Annual Report 2025: https://cdn.ceps.eu/2025/12/AnnualReport2025_FinalN.pdf
- EU Payment Observatory 2025 Summary: https://single-market-economy.ec.europa.eu/document/download/8aabc383-52ce-49a9-a197-b4c49dc79a64_en?filename=Summary+2025.pdf
- EU Payment Observatory Annual Report 2024: https://single-market-economy.ec.europa.eu/document/download/d3f9aa5a-c33e-40d0-a867-5c0198ee7a75_en?filename=EU+Payment+Observatory_Annual+Report+2024_EA-01-24-061-EN-C.pdf
- European Commission – late payments (1 in 4 bankruptcies): https://single-market-economy.ec.europa.eu/smes/sme-strategy/late-payment-directive/observatory-homepage_en
- Euronews – €275bn cost: https://www.euronews.com/business/2023/09/05/what-effect-can-late-payments-have-on-small-businesses
- Intrum 2026 data (via Debitura): https://www.debitura.com/collection-report
- Cyprus late payment law (Andreas Neocleous & Co): https://www.agplaw.com/the-law-on-late-payments-in-commercial-transactions-in-cyprus/
- Statutory interest and €40 (Harris Kyriakides): https://www.harriskyriakides.law/insights/news/cyprus-implements-new-eu-directive-on-combating-late-payment-in-commercial-transactions
- Malta statutory rate reference: https://finance.gov.mt/resources/late-payments/
- CYSTAT figures (Cyprus Mail): https://cyprus-mail.com/2025/09/11/small-businesses-keep-cyprus-economy-humming
- Business size breakdown (PIO): https://pio.gov.cy/en/press-releases-article.html?id=24988
- Cybooks: https://cybooks.com.cy/
- Stripe fees by country: https://help.studioninja.co/en/articles/10269673-stripe-fees-in-different-countries
- BoC 1bank reduced charges (older): https://www.bankofcyprus.com/globalassets/cyprus/org_methods/commissions_charges_previous_editions/eng/--1bank_.pdf
- BoC charges, legal entities Jan 2026: https://www.bankofcyprus.com/globalassets/cyprus/org_methods/commissions--charges-current/eng/commissions-and-charges-legal-entities-01_2026.pdf
- TrueLayer – iDEAL/Wero pricing: https://truelayer.com/discover/ec-wero-vs-pay-by-bank/
- YC Requests for Startups: https://www.ycombinator.com/rfs
- Money20/20 Europe 2026 (agentic AI): https://fintechnews.ch/?p=83981
- Europe FinTech Awards 2026: https://www.fintechawardseurope.com/2026-winners/
- BoC Hackathon 6.0 winners: https://www.cbn.com.cy/article/120528/boc-fintech-hackathon-6-0-empowering-innovation-in-the-new-era-of-fintech
