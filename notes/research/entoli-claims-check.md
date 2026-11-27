# Entoli claims check (researched 2026-11-27)

Method: WebFetch (page read; the tool summarises with a small model, so quotes are as returned, not independently re-verified) vs WebSearch (snippets only). Quality: P = primary (company/regulator), N = news, T = trade/vendor blog, S = search snippet only.
Note: the "page read" results are model-summarised extracts, not raw text. Treat quotes as likely-accurate but re-open before putting on a slide.

## 1. DANAI

| Sub-claim | Verdict | Evidence |
|---|---|---|
| Launched 9 Nov 2026, name DANAI, "island's first AI banking assistant" | CONFIRMED | Cyprus Mail, "Monday 9 November" (year from footer), N. READ. https://cyprus-mail.com/2026/11/09/bank-of-cyprus-launches-islands-first-ai-banking-assistant. DOM: added 9 Nov 2026. FF News dated 10 Nov 2026. Cyprus Mail gives no separate go-live date. |
| Built with Avenga | CONFIRMED | Cyprus Mail: Avenga "an AI-focused digital engineering and consulting company". READ. |
| Greek + English | CONFIRMED | "is available in Greek and English" (Cyprus Mail, READ). |
| Balances, transactions, card/payment details, IBAN, loan info | CONFIRMED (DOM only) | DOM: "check bank account balances", "view recent transactions", "find your IBAN", "get information about loan products and loan payments". READ, updated 26 Nov 2026. https://dom.com.cy/en/live/digest/bank-of-cyprus-has-launched-the-islands-first-ai-powered-banking-assistant/ . FF News and Cyprus Mail do NOT list these. DOM is N/likely bank-supplied text. |
| "Read-only, does not move money" | PARTLY | No source says "read-only". DOM lists only informational functions plus blocking a lost/stolen card (that is an action, so "read-only" is wrong). DOM says it "does not provide financial advice or select banking products". Say "no payments listed", not "read-only". |
| Koushis "pioneers in the adoption of Agentic AI" | CONFIRMED | "Today's announcement places us among the pioneers in the adoption of Agentic AI, and this is only the first step." Cyprus Mail and FF News (READ both). He is Chief Technology and Operations Officer. https://ffnews.com/news/bank-of-cyprus-launches-island-s-first-ai-banking-assistant-a3f47f78 |
| BoC-Avenga plan to let users perform transactions via conversational AI | CONFIRMED, but from Dec 2025 announcement, not DANAI launch | Cyprus Mail 17 Dec 2025, READ: users will be able to "perform transactions, access services, receive guidance and obtain support" via "conversational, AI-powered interactions". https://cyprus-mail.com/2025/12/17/bank-of-cyprus-partners-with-avenga-for-new-ai-digital-platform . The Nov 2026 articles only say capabilities will expand regularly (no transactions mentioned). No timeline given. |

Search-snippet only: Cyprus Mail Dec 2025 also frames it as Microsoft Azure AI based (S, not verified).

## 2. Cyprus fraud numbers

| Claim | Verdict | Evidence |
|---|---|---|
| EUR 10.3M+ online fraud losses 2025 (Police via CNA) | CONFIRMED | "The cases involved the theft of EUR 10,352,540, $4,185,955 and GBP 5,272" (921 cases). Sigmalive, 28 Jul 2026, N, READ. https://en.sigmalive.com/?p=74782 . Caveat: it is three currencies; the EUR figure alone is 10.35M, do not add the USD/GBP. Wording "losses" vs "theft" in reported cases: say "reported to police". |
| 75% of fraudulent credit transfers = manipulation scams | CONTRADICTED for H2 2025 / PARTLY | Sigmalive 25 Aug 2026 (ECB/CBC H2 2025 data, READ): "accounted for 70% of credit transfer incidents". The 75% figure is in Finance Magnates dated 28 Aug 2025 (READ): "75% of fraudulent credit transfers involved scams where victims were manipulated", i.e. the earlier period (likely H2 2024, period not confirmed in the read). Use 70% (H2 2025) or label 75% as the 2025 report. https://www.financemagnates.com/fintech/card-fraud-accounts-for-94-of-payment-fraud-cases-in-cyprus-central-bank-says |
| Cyprus highest average fraudulent credit transfer value in euro area | CONFIRMED (H2 2025 report) | "Cyprus recorded the highest average value of a fraudulent credit transfer among euro area countries." Sigmalive https://en.sigmalive.com/?p=79369 , 25 Aug 2026, N, READ. Not in the 2025 Finance Magnates piece. The source is Sigmalive reporting the Central Bank; the CBC original was not read. |
| Payment fraud value +16% to about EUR 3.7M in H2 2025 | CONFIRMED | "The value of payment fraud in Cyprus increased by 16% to almost EUR 3.7 million in the second half of 2025." Same Sigmalive page, READ. Not in Finance Magnates piece. |
| BoC phone-fraud warning July 2026 | NOT FOUND / PARTLY | Search snippet (S) mentions a Sigmalive report dated 8 Jul 2026, unread (my guessed URL 404). The read page https://en.sigmalive.com/?p=76515 is a BoC notice dated 6 Aug 2026 ("will ever ask for sensitive banking information or request money transfers over the phone"), so August, not July. Cyprus Mail 3 Jul 2026 (S): police, not BoC, warned about scam calls. Do not cite "July 2026" until the 8 Jul article is opened. |

## 3. Competitors / context

All "what it does" lines below are from vendor or trade sources unless noted; none checked against technical docs.

- **Payman**: PARTLY. Own site (READ, https://paymanai.com) now positions as "Agentic AI That Does the Banking. Under Your Control." for banks/credit unions; the read portion said nothing about spend limits, payee allowlists or approvals (only the first 100k chars read). Third-party directories (S, dupple.com, justcall) say spending limits, pre-approved payees, human approval for agents paying humans. Product may have pivoted; docs.paymanai.com did not resolve. Plan description: unverified from primary source.
- **Skyfire**: PARTLY. Own site (READ, https://skyfire.xyz): identity and payment infrastructure for agents; KYA is "an extensible identity token", binds platform, agent and human principal, and "User mandate for merchant, product, and amount". The page did not mention budgets or spend limits (a 2024 TechCrunch snippet, S, is the only budget lead). Identity: confirmed. Budgets: not confirmed.
- **Nekuda**: CONFIRMED (via snippets S, mostly company/PR sources). SDK centred on "mandates" recording what a user authorised an agent to buy; $5M round led by Madrona with Amex Ventures and Visa Ventures (May 2025, businesswire/crowdfundinsider). It is a card-payments wallet SDK for agent purchases, not B2B payment-run checking.
- **Visa Intelligent Commerce**: CONFIRMED. Announced 30 Apr 2025 at Visa Global Product Drop; partners include "Anthropic, IBM, Microsoft, Mistral AI, OpenAI, Perplexity, Samsung, Stripe" (Visa press release, P, S only; page not opened). Tokenised credentials, user spending limits and conditions. "With Anthropic/OpenAI/Microsoft" means named collaborators in the press release, not a shipped integration. https://usa.visa.com/about-visa/newsroom/press-releases.releaseId.21361.html
- **Mastercard Agent Pay**: CONFIRMED (S, Mastercard press release April 2025). "Agentic Tokens", agents must be "registered and verified", consumers control what the agent may buy. Card rails, consumer commerce.
- **Ant/Mastercard/Visa Know-Your-Agent (Sept 2026)**: CONFIRMED but weaker than "framework" suggests (S). Announced ~9-10 Sep 2026 (Biometric Update, PYMNTS, TNW, TechNode). Per snippets: collaboration to explore common principles; each keeps its own verification process; "none of the sources describe a finished, shared technical standard".
- **FIS issuer-facing offering**: CONFIRMED (S, PYMNTS/Payments Dive/The Paypers). Launched 12 Jan 2026 with Visa and Mastercard; lets issuers use KYA data and card details; availability stated as end Q1 2026 (press release) vs 1 Apr (Payments Dive).
- **Google AP2 "mandate"**: CONFIRMED (S). Intent Mandate, Cart Mandate, Payment Mandate; signed credentials, audit trail. Announced Sept 2025 (TechCrunch 16 Sep 2025 in results). "Mandate" is also Skyfire/Nekuda wording, so the term is not ours to claim.
- **ACI July 2026 liability statement**: PARTLY. ACI blog READ, https://www.aciworldwide.com/blog/agentic-commerce-trust-fraud-liability-checkout : author Pierce Rohrmann quoting Adriana Iordan, SVP: "Accountability, for Iordan, is where the market is least ready" and "the other half is still unbuilt". Page gave no date, so "July 2026" is unverified. It is an opinion piece from a vendor, not an official ACI statement. Industry snippets (Worldpay, Chargebacks911, TechInformed) say liability is unsettled.

Positioning takeaway: nearly all of these cover agent-initiated card purchases by consumers (identity, tokens, mandates). Our plan (B2B supplier payment runs, deterministic checks, hold, human approval at the bank) was not found described by any of them, but absence of search results is not proof nobody does it.

## 4. MCP technical note

MCP Python SDK README (READ, https://github.com/modelcontextprotocol/python-sdk, MIT): "Speak every standard transport: stdio, Streamable HTTP, and SSE." Install via uv/pip as `mcp[cli]`. Claude Code docs (READ, https://code.claude.com/docs/en/mcp): local stdio via `claude mcp add --transport stdio <name> -- <cmd> [args]`, HTTP via `claude mcp add --transport http <name> <url>`; SSE deprecated. So a Python stdio server works with Claude Code CLI directly, and a streamable HTTP server on localhost should too (not tested by me). Claude Desktop on Linux: PARTLY. Snippets (S, technobezz, a community README) say Anthropic released an official Linux beta on 30 Jun (year not stated in the snippet) with MCP support, config at `~/.config/Claude/claude_desktop_config.json` (community docs); I did not open Anthropic's own page and the support article says the app's local MCP servers use stdio config. Remote HTTP servers in Desktop usually go through the connectors UI, which I did not verify. The Python SDK README does not list specific clients; other clients are untested here. Practical advice: demo with Claude Code CLI + stdio (verified docs), keep Desktop as untested backup, and run one end-to-end test on the demo laptop before stage.

## Safe to say on stage
- BoC launched DANAI on 9 Nov 2026, built with Avenga, Greek and English, for common banking queries (Cyprus Mail, DOM).
- BoC's CTO called it a step among "the pioneers in the adoption of Agentic AI" and said it is "only the first step".
- BoC and Avenga said in Dec 2025 that users will be able to perform transactions through conversational AI (a plan, not shipped).
- Cyprus Police reported EUR 10,352,540 stolen in 921 online fraud cases in 2025 (Sigmalive, citing CNA).
- Central Bank data: Cyprus had the highest average fraudulent credit transfer value in the euro area in H2 2025, and payment fraud value rose 16% to almost EUR 3.7M. Manipulation scams were 70% of credit transfer incidents in H2 2025.
- Visa, Mastercard, FIS and Google have each announced agent-payment frameworks; they focus on agent purchases by consumers on card rails.
- Industry commentary says liability for agent mistakes is unresolved.

## Do not say
- "DANAI is read-only" or "cannot do anything": it can block a lost/stolen card (DOM).
- That DANAI lists loan info per every outlet: only DOM lists it.
- "75% of credit transfer fraud is manipulation" for 2025: the H2 2025 figure is 70%; 75% is the earlier report.
- "BoC warned about phone fraud in July 2026": unconfirmed; the notice we read is 6 Aug 2026.
- "ACI said in July 2026 ...": the date was not found; it is a vendor interview-style blog.
- That Payman offers payee allowlists, or that Skyfire offers budgets: not confirmed from primary sources.
- That Anthropic/OpenAI/Microsoft "ship" Visa's product: they are named partners in a 2025 press release.
- That Know-Your-Agent is a finished standard.
- That nobody does what Entoli does: not proven.
- That it works in Claude Desktop on Linux: untested.
