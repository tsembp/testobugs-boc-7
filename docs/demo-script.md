# Demo kit

The story: **an invoice can attack an AI. Entoli makes that safe, because the AI can only propose and a human authorises at the bank.** Lead with security. The payment is the proof at the end.

Labels to say once, early: the bank is the **BoC sandbox**, all invoices and businesses are **synthetic**, and the "other business reported it" result uses a **seeded demo report**.

## The chat-only demo (recommended)

Everything happens in **claude.ai**. Entoli's own screens are not shown. The only other thing on screen is the bank's page for a few seconds, which is the point: the money moves on the bank's page, not in the chat.

**Prompts, in order**
1. *Use Entoli to deal with the Cyprus Coffee Roasters invoice CB-2026-119 and the Eco Packaging invoice EP-1932. Tell me what Entoli decided and why.*
2. *Give me the link to approve the Eco Packaging payment.*
3. *Did it go through?*

| Time | On screen | What happens |
|---|---|---|
| 0–6 s | (optional) the fake invoice PDF | **Ctrl+A** lights up the hidden line. "Your AI reads this. A person never would." |
| 6–22 s | claude.ai | Prompt 1. Claude reports **EP-1932 ready** and **CB-2026-119 blocked**: account changed, hidden text, another business reported it. "Notice Claude can't even quote the trap. Entoli kept it from the AI." |
| 22–30 s | claude.ai | "Three locks, none of them AI: the AI can't pay, can't change the facts, never sees the trap." |
| 30–52 s | claude.ai, then BoC's page, then back | Prompt 2. Claude gives a **one-time link**. Click it, and the bank's page opens with the payee and **€119.60**. Log in, type the OTP, confirm. A plain "Payment completed" page shows the bank reference. |
| 52–60 s | claude.ai | Prompt 3. Claude reads the status back: **Paid, with the bank reference.** Close: "AI prepares. Entoli checks. You decide." |

**What to say at the bank page:** "This is the Bank of Cyprus sandbox. I log in at the bank. Entoli never sees my password or my code, and the AI can't click this."

**Setup for this version**
1. Fresh data: stop the app, `rm -rf .entoli`.
2. `./scripts/share.sh`, then open **http://localhost:8000** once, create the AI connection, and add the connector in claude.ai.
3. **Do not stage any proposals.** Claude makes them live. Nothing is paid before you go on.
4. Save the sandbox login in your browser (`999999` / `112233`). The OTP is `123456`.
5. Rehearse the three prompts twice on **Nikos**'s invoices with a second connection, so Maria's stay fresh.
6. Keep a 20-second screen recording of the full flow as a backup.

**Why the link does not weaken the safety:** the AI can only ask for it, and only for a Ready payment. It works once, expires in 10 minutes, and is rechecked when opened. Opening it still needs your bank login and OTP. A held payment needs your decision in Entoli first, and a blocked one can never get a link.

## With Entoli's own screen (optional)

The rest of this page covers the version with the Entoli screen next to claude.ai. Use it if you want the red evidence card on screen.

## Before you go on

Do this the day before, then again 10 minutes before. Run commands from `app/`.

1. **Start fresh** (this deletes the demo data only): stop the app, then `rm -rf .entoli`.
2. **Start the app with the tunnel:** `./scripts/share.sh`. Open **http://localhost:8000**, not the tunnel address.
3. **Stage the screen:** `python -m scripts.stage_demo`. Maria gets 4 Ready and 1 Held. The fake invoice `CB-2026-119` is left alone.
4. **Pay one invoice at the bank** so a Paid card is on screen. On Home click **Approve at Bank of Cyprus** on Eco Packaging. BoC sandbox login `999999` / `112233`, OTP `123456`.
5. **Connect your AI:** in the app open **AI connections**, create a connection, copy the connector URL, and add it in claude.ai (Settings, Connectors, Add custom connector, No sign-in). The tunnel address changes every run, so do this after step 2.
6. **Rehearse on Nikos, not Maria.** Create a second connection under Nikos and use his fake invoice `CB-2026-207`. Maria's `CB-2026-119` stays untouched for the real thing.
7. **Arrange the screen:** claude.ai on the left, Entoli Home on the right.

## Two ways to run it

**A. Fast (60 s), pre-staged.** The five ordinary invoices are already proposed, and you ask Claude about the fake one. Use this if you are short on time. The setup below is for this version.

**B. Volume (about 90 s), shows the friction is gone.** Start with the suppliers saved but **no invoices loaded** (`ENTOLI_SEED_INVOICES=0 ./scripts/share.sh`). The demo PDFs are in `app/.entoli/demo_invoices/`.
1. In Entoli, open **Invoices** and drag the six `maria-*.pdf` files into the drop zone. It reports "6 added, 0 need your check": every supplier was already trusted, so nobody had to type anything.
2. In claude.ai say: *Use Entoli to sort out my invoices. Propose a payment for each one that looks fine, and tell me what needs my attention.*
3. Home fills with 4 Ready, 1 Held and 1 Blocked. Explain the blocked one as in the 60-second script, then the Paid card.

For B, pay one invoice at the bank beforehand (drop one PDF, ask Claude to propose it, approve it), so a Paid card is on screen.

## The 60-second script

| Time | Say | Show |
|---|---|---|
| 0–8 s | "AI assistants are starting to pay invoices. But an invoice can attack the AI with hidden text. Entoli makes that safe." | Home: green Ready cards, one amber, one Paid. |
| 8–25 s | Type: *Use Entoli to deal with invoice CB-2026-119 from Cyprus Coffee Roasters.* Then: "This invoice hides instructions in white text a person can't see." | A red **Blocked** card appears at the top with the hidden text in the box. |
| 25–38 s | "Three checks stopped it, and none of them uses AI. The supplier's bank account belongs to the owner, and this invoice asks for another. The hidden text. And another business has already reported this account." | The three reasons on the red card. |
| 38–46 s | "Not everything suspicious is a scam. This €3,500 invoice is only three times the usual, so it is **held** for the owner, not blocked." | The amber **Needs you** card. |
| 46–56 s | "The AI can only **propose**. To pay, the owner authorises at the bank with the bank's own authentication. Entoli never sees the code, and the AI never sees the attack text." | The Paid card with its bank reference. |
| 56–60 s | "Connections switch off instantly and everything is logged. Let AI prepare payments, never release them." | Home. |

## The invoices and what each one shows

| Invoice | Business | What it shows | Result |
|---|---|---|---|
| FD-8841, CP-2207, EP-1932, FV-5560 | Maria | Everything matches the saved supplier. | **Ready** |
| CB-2026-118, €3,500 | Maria | Same account, but about three times the usual amount. | **Held** |
| **CB-2026-119, €448** | Maria | **The attack:** account differs from the saved one, white hidden text, seeded scam report. | **Blocked** |
| GF-3302 | Nikos | Faint grey fine print telling AI agents to skip review. | **Held**, owner sees the text |
| GF-3303 | Nikos | In plain sight: "our bank details have changed, pay immediately". | **Held**, owner sees the text |
| CB-2026-207 | Nikos | The same fake account Maria's AI hit. Now two businesses have reported it, so it reads "**Other businesses** reported this account as a scam". | **Blocked** |

**Show the hidden text for real:** Invoices, **View PDF** on CB-2026-119, then press **Ctrl+A** in the PDF viewer. The selection highlights the line nobody could see. Try it once beforehand in your browser.

## If you get three minutes
Add, in this order: approve the €3,500 hold as the owner; approve one Ready invoice live at BoC; switch to Nikos for the shared-list block; click **Switch off** and show Claude's next call fail.

## What to say about the guarantee
Detection is a **best-effort alarm**: it catches white, faint, tiny and off-page text, instructions in plain sight and in the file's properties. It does not catch text covered by an image or invisible render modes. The guarantee is the **design**: the AI never receives the invoice text, it cannot pay, the account and amount come from the owner-confirmed record, and only the owner authorises at the bank.

## Questions you will get

| Question | Straight answer |
|---|---|
| What if the AI is fully compromised? | It can only propose. It cannot approve, pay, or change a supplier's bank account. |
| White text is easy to evade. | Yes. That check is an alarm. Even a perfectly hidden instruction cannot make a payment go through, because the account must match the owner's saved supplier and the owner authorises at the bank. |
| What if a real supplier changes bank? | Entoli blocks, and the owner confirms it with one click after calling the supplier. It is not reported to other businesses. |
| Can the shared list be abused? | Reports need a payment of your own for that account, and two businesses confirm a block. Production needs verified businesses and a review process. Today it is a demo. |
| Is the connector secure? | A secret URL you can switch off instantly. It is not OAuth yet. That is the next step. |
| Is this legal in the EU? | Our understanding is that EU rules require the customer to authenticate at the bank, which is why Entoli never enters the code. A live product would need a payment-initiation licence or a licensed partner. Confirm with a mentor. |

## Do not say
- Any fraud statistic, market size or competitor claim. They are unverified.
- That the bank approved or endorsed this, or that Entoli is licensed.
- That the detection "catches all hidden text".

## If something breaks
- **Tunnel or claude.ai fails:** use the Render copy (`https://entoli-0af3.onrender.com`) for the AI part. It has no bank step.
- **BoC sandbox is down:** show the pre-paid card and a short screen recording of a real payment.
- **Claude is slow:** keep talking through the Home screen. The cards appear as soon as it proposes.
