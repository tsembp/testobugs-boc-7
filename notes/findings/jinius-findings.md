# Jinius findings and integration-environment status
Written 26 Nov 2026 (Thu night). Update this file tomorrow when Jinius replies in Slack `#jinius`.
Labels: **VERIFIED** (we saw it ourselves), **DOCUMENTED** (official page text, not tested), **REPORTED** (other participants/organisers in Slack, not verified by us), **UNVERIFIED**.

## 1. Bottom line (as of Thursday night)
- **We have no Jinius API documentation yet.** The only public Jinius pages (`business.jinius.com.cy/support`, services) describe the product, not a developer API. The Help Center (`help.jinius.com.cy`) returned 403 to our research tools.
- **Our registration on the integration environment is blocked** at the last step (Validate Account). We asked in `#jinius`. Nothing depends on Jinius for the main plan; Jinius is an upside (possible EUR 2,000 "Best use of Jinius APIs" prize and a stronger adopter story).
- **Do not claim a Jinius integration** until we have actually called something. For now it is PLANNED/UNVERIFIED.

## 2. What the official sources say
| Source | What it says |
|---|---|
| Technical Specifications (official, read) | Lists "Jinius APIs: https://business.jinius.com.cy/support/" and six guides "in this order": register a User and Legal Entity on the **Integration Environment**; generate Client Id and Secret; use Jinius APIs with Postman; set up Mock Payment Settings; Remittance Management feature info; Jinius API Technical Guide. Titles only; content not seen by us. |
| Slack (organiser, Thu 26 Nov 12:59) | Updated link for Jinius APIs: `https://b2b.integration.platform.cy/`. "Any requests for Jinius please give us a shout in #jinius." |
| Evaluation guide / Open Day | Special prize: Best use of the Jinius APIs, EUR 2,000 (Jinius by Bank of Cyprus). No rubric published for it. |

## 3. What the public Jinius support page says (DOCUMENTED, pasted by us, not tested)
- **Payments:** a company can add a BoC IBAN to get paid (only Bank of Cyprus IBANs accepted). To pay others there are two options: (a) **1bank B2B APIs**: Jinius is "already integrated with the Bank's available B2B APIs to initiate payment instructions"; needs the BoC B2B APIs application form signed in person with a Relationship Officer, an 8-digit company UserID entered under Payment Settings > Pay Others, authorisation valid 365 days. (b) pay instantly with no setup, redirected to 1bank for every payment.
- **Remittance Management (ERP integration):** the payer's ERP exports pending payments; Jinius groups them by supplier and initiates payments in 1bank through the B2B APIs; execution updates are fed back to the ERP. Recipients get detailed payment information to match payments to invoices and credit notes.
- **Invoice Management:** sellers send invoices/credit notes from their ERP through Jinius to buyers' systems; partial or full settlement through 1bank is possible from the UI. If both sides are not integrated, invoices are accessed in the user interface.
- **Integration requests** go to `help@jinius.com.cy` naming the IT vendor (vendors listed include SAP, Microsoft Dynamics, Oracle, Soft1, JD Edwards and others).
- **Nothing on that page describes a public developer API, endpoints, authentication or an OpenAPI file.**

### Why this matters for Payment Run Guard (hypothesis, not validated)
Jinius already groups supplier payments and sends them through the same B2B API we tested in the BoC sandbox (see `boc-sandbox-findings.md`). A pre-payment check layer would sit between the ERP/payment file and that step. Ask a Jinius/BoC mentor whether that fits or already exists.

## 4. Integration-environment registration (what we did)
Environment: `https://b2b.integration.platform.cy/` (we confirmed the address bar). Do NOT use `b2b.jinius.com.cy` (production, real fees: Basic EUR 15/month, onboarding about EUR 90-120 + VAT).
| Step | What we entered / saw |
|---|---|
| Register business | Country Cyprus; "My company is a registered legal entity" |
| Business details | Legal entity name **TESTOBUGS TEST LTD**; registration no. `HE999001`; TIN `99999001X`; VAT `CY99999001X`; address 1 Test Street, Nicosia 1000; industry any (all placeholder values) |
| Subscription | Basic (shown prices: EUR 15/month + EUR 90 onboarding; shouldn't be charged in the integration environment per an organiser, REPORTED) |
| Documents | Uploaded generated placeholder PDFs from `scratch/jinius-test-docs/` (clearly marked test; not real ID/company documents; do not commit that folder) |
| Validate Account | Account holder TESTOBUGS TEST LTD; IBAN `CY58002001950000999900009999` (made up, passes mod-97 checksum; the seeded BoC sandbox IBANs FAILED the form's check); bank Bank of Cyprus; BIC BCYPCY2N |
| Blocker | Form asks to send EUR 1 to a Jinius IBAN and tick "transfer was made". We did NOT pay or tick. **Submit shows "Something went wrong, please try again later."** Reported in `#jinius` with a screenshot (post time to be recorded). |

## 5. What other participants reported in Slack (REPORTED, Thu 26 Nov)
- After registration the application "is under review ... within the next two business days".
- One team used mocked documents and paid EUR 1 and was still pending.
- An organiser/Jinius person (Angelos) said no payment should be needed on the integration environment and offered to approve a legal entity if its name is posted in `#jinius`.
- Another participant's legal entity was approved by name that way (we saw only the offer, not the approval).

## 6. What we still need to find out (questions asked or to ask)
1. Which API does the "Best use of Jinius APIs" prize expect: remittance, invoices, or payments? (asked in `#jinius`)
2. Can the remittance API be called programmatically from our app? Where are the Technical Guide and Postman collection? (asked)
3. Does the integration environment give a client ID/secret and mock payment settings as the spec says (step 2 and 4 of the six guides)?
4. Can a checked payment batch be handed to Jinius before it goes to 1bank (the Payment Run Guard story)?
5. Is an approved legal entity enough to call the APIs, or is any BoC B2B setup needed?

## 7. Next steps
- Tomorrow (Fri): check `#jinius` for a reply; if none, ask at the mandatory mentoring (19:30) and in the F1 form (ask for Jinius API access).
- Once approved: log in at the integration URL and follow the six guides in order; screenshot each step; record endpoints, auth, base URL and sample calls in a new section here. Never paste client secrets into chat or commit them.
- Decision rule: if there is no callable API by Saturday noon, drop Jinius from the demo and keep it as a roadmap slide (labelled PLANNED). Do not build on assumptions.

## 8. Housekeeping
- Save the Jinius login (email + password) in a password manager, not in the repo or chat.
- `scratch/jinius-test-docs/` and this file are team notes; keep them out of the public hackathon repository (CC BY-SA 4.0).
