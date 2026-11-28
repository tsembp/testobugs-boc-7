# Pitch

**One sentence:** AI assistants are about to pay our invoices and book our trips. Entoli is the safety layer that lets them prepare payments without ever being able to release one.

Judging weights: Technology and Integration 40%, Impact and Business 40%, Innovation 20%. Evidence labels: **live** (works now), **sandbox** (BoC sandbox), **synthetic** (made-up data), **planned**.

## Who it is for
- **First customers: small businesses.** Owner-managed companies that pay suppliers by bank transfer, with no fraud team, and their bookkeepers. This is a choice we have not validated with customers. Do not quote market sizes.
- **The same engine reaches consumers and larger companies.** Consumer purchases run through the same checks. A hotel booking has already completed as a real BoC sandbox payment (**live, sandbox**). Larger companies would plug it into approval workflows later (**planned**).
- **Banks are the other customer:** they want AI-initiated payments to be safe. A partnership idea, not agreed with anyone.

## Slides (about 3 minutes plus the live demo)

**1. Problem (20 s).** AI assistants are starting to read invoices and prepare payments. An invoice is untrusted input: hidden text, a changed bank account, a fake "our details changed" notice. If the AI can be fooled and the AI can pay, money moves. *We separate those two things.*

**2. Live demo (60 s).** Follow `docs/demo-script.md`. Claude is asked to pay a fake invoice with white hidden text. Entoli blocks it and shows the owner the evidence. An unusual but honest €3,500 invoice is only held. A Paid card shows a real sandbox payment that a human authorised.

**3. Same engine, any payment (20 s). The flight slide.** Draw it as a flow, not a screenshot:

> *You:* "Book me the Larnaca to Athens flight, up to €500."
> *AI:* finds an offer and **proposes** the payment.
> *Entoli checks* your confirmed trip (route, date, passenger, budget) against the airline's quote and recipient.
> • €480, everything matches: **Ready**
> • €560, over your budget: **Held** for you
> • Account swapped by the page: **Blocked**
> *You approve at Bank of Cyprus.* The AI never pays.

Say: "The same engine already paid a real sandbox hotel booking." Label: **flight data is synthetic, and the airline confirmation is simulated**. Do not say the AI "books" anything.

**4. How it works (30 s). Three layers, none of them AI.**
- The AI can only propose. It cannot approve, pay, or change a supplier's bank details, and it never receives the invoice text.
- Fixed checks decide: nine rules compare each payment with the owner's saved suppliers, the confirmed invoice or trip, and a shared scam list.
- A human authorises at the bank with BoC's own login and OTP, as EU strong authentication requires. Entoli never sees the code.

**5. Technology and integration (30 s).**
- BoC sandbox: token, JWS signing, payment initiation, the customer authorisation redirect with a one-time state bound to the browser, execution to a bank reference (**live, sandbox**).
- A real MCP connector Claude connects to through claude.ai, scoped per AI and switchable off instantly (**live**).
- Idempotency, frozen payment values, a recheck before the bank, per-business isolation, and 128 automated tests.

**6. Impact and business (30 s).**
- Measurable in a pilot: time saved preparing and reviewing payments, genuine problems caught, legitimate payments wrongly held.
- The shared scam list improves with every business and never reveals who reported. Today it is a demo fixture.
- Options, not facts: a per-business subscription, or a bank partnership. A launch needs a payment-initiation licence or a licensed partner.

**7. Innovation and roadmap (30 s).**
- Most payment tools assume a human reads the invoice. We designed for an AI reading it: it is kept away from the attack text and cannot pay.
- Works with any AI that speaks MCP and needs no change to the bank.
- Next (**planned**): OAuth for the connector, batch payments with one signatory authorisation, a verified scam-sharing network, a licensed launch.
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
| Is the flight real? | The flight data and airline confirmation are synthetic. The payment engine and the BoC sandbox payment are real. |
