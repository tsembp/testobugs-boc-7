# Pitch

**One sentence:** AI assistants are about to handle our supplier invoices. Entoli is the safety layer that lets them prepare payments without ever being able to release one.

Judging weights: Technology and Integration 40%, Impact and Business 40%, Innovation 20%. Evidence labels: **live** (works now), **sandbox** (BoC sandbox), **synthetic** (made-up data), **planned**.

## Who it is for
- **Businesses paying supplier invoices.** Owner-managed companies that pay suppliers by bank transfer and have no fraud team, plus the bookkeepers who look after several of them. This is a choice we have not validated with customers. Do not quote market sizes.
- **Invoices only, for now.** We do not show consumer purchases. The same engine could cover them later (a hotel booking already completed as a real BoC sandbox payment in an earlier version), but that is **planned**, not part of the pitch.
- **Banks are the other customer:** they want AI-initiated payments to be safe. A partnership idea, not agreed with anyone.

## Why an AI at all, and where the friction went
The AI is not there to press "pay" for one invoice; a button is faster. It is there for volume: a pile of invoices in different formats every week, read, matched to the right supplier, sorted, with only the exceptions reaching the owner. Entoli is what makes that safe.

The owner's work is: **drop the PDFs in, then approve at the bank.** Entoli reads each PDF itself. An invoice from a supplier the owner already trusts is added automatically, and only a new supplier or an unreadable field asks for a check. The AI never feeds the records, so it cannot set an account or an amount. Real intake (email forwarding or accounting software) is the next step (**planned**).

## Slides (about 3 minutes plus the live demo)

**1. Problem (20 s).** AI assistants are starting to read invoices and prepare payments. An invoice is untrusted input: hidden text, a changed bank account, a fake "our details changed" notice. If the AI can be fooled and the AI can pay, money moves. *We separate those two things.*

**2. Live demo (60 s).** Follow `docs/demo-script.md`: all in the Claude window, with one hop to the bank's own page. Claude is asked to deal with two invoices. Entoli splits them into Ready, Held and Blocked. The fake invoice with white hidden text is blocked and the owner sees the evidence. An unusual but honest €3,500 invoice is only held. A Paid card shows a real sandbox payment that a human authorised.

**3. How it works (40 s). Three layers, none of them AI.**
- The AI can only propose. It cannot approve, pay, or change a supplier's bank details, and it never receives the invoice text.
- Fixed checks decide: nine rules, plus text checks, compare each payment with the owner's saved suppliers, the invoice Entoli read itself, and a shared scam list.
- A human authorises at the bank with BoC's own login and OTP, as EU strong authentication requires. The AI can hand the owner a one-time link, but only the owner's bank login can authorise. Entoli never sees the code.

**4. Technology and integration (30 s).**
- BoC sandbox: token, JWS signing, payment initiation, the customer authorisation redirect with a one-time state bound to the browser, execution to a bank reference (**live, sandbox**).
- A real MCP connector Claude connects to through claude.ai, scoped per AI and switchable off instantly (**live**).
- Idempotency, frozen payment values, a recheck before the bank, per-business isolation, and over 130 automated tests.

**5. Impact and business (30 s).**
- Measurable in a pilot: time saved preparing and reviewing payments, genuine problems caught, legitimate payments wrongly held.
- The shared scam list improves with every business and never reveals who reported. Today it is a demo fixture.
- Options, not facts: a per-business subscription, or a bank partnership. A launch needs a payment-initiation licence or a licensed partner.

**6. Innovation and roadmap (30 s).**
- Most payment tools assume a human reads the invoice. We designed for an AI reading it: it is kept away from the attack text and cannot pay.
- Works with any AI that speaks MCP and needs no change to the bank.
- Next (**planned**): email and accounting-software intake, OAuth for the connector, batch payments with one signatory authorisation, a verified scam-sharing network, a licensed launch.
- Close: **"Let AI prepare payments, never release them."**

## Claim boundaries
- **Never state:** fraud statistics, market size, competitor comparisons, DANAI claims (all unverified). That the bank endorsed this. That Entoli is licensed. That detection "catches all hidden text". That the AI "books" or "pays".
- **Say once, early:** BoC sandbox, synthetic data, seeded demo report.
- **EU law:** say "our understanding is that EU rules require the customer to authenticate at the bank" and have a mentor confirm.
- **Weaknesses, straight:** detection is an alarm and the guarantee is the design.

## Tough questions
| Question | Answer |
|---|---|
| Why not just a human check? | We keep the speed of AI and ask the human only for the one decision that needs them. |
| What if the AI is fooled? | It can only propose. It cannot pay or change a supplier's account. |
| Who is the customer? | An owner-managed business that pays suppliers by bank transfer and has started to let an AI help with the paperwork, and the bookkeeper who looks after several of them. |
| Is it licensed? | Not yet. The sandbox needs no licence. A launch needs one or a licensed partner. |
| How do you make money? | Per-business subscription or a bank partnership. Pricing is untested. |
| Why use an AI to pay an invoice? | For one invoice you would not. The value is a pile of them: the AI reads, matches and sorts, and only exceptions reach the owner. |
| How do invoices get in? | Today the owner drops the PDFs in and Entoli reads them itself. Email and accounting-software intake is next. |
