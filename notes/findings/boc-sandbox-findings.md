# BoC sandbox: verified findings and team cheat sheet
Tested 26 Nov 2026 (Thu night) from a Fedora Linux machine with curl, against the BoC **sandbox**. Nothing here is production capability.
Labels: **VERIFIED** = we ran it and saw the result. **DOCUMENTED** = in official docs/OpenAPI, not run. **UNVERIFIED** = not tested.

> Secrets: never commit `.env`, client secret, tokens or signed payloads. The repo must be public (CC BY-SA 4.0), so add `.env` to `.gitignore`. Our env var names: `boc_sandbox_client_id`, `boc_sandbox_secret`.

---

## 1. Base URLs (VERIFIED)
- PSD2 base: `https://sandbox-apis.bankofcyprus.com/df-boc-org-sb/sb/psd2`
- Signing helper (sandbox only): `https://sandbox-apis.bankofcyprus.com/df-boc-org-sb/sb/jwssignverifyapi/sign`
- Portal: `https://sandbox.bankofcyprus.com` (My apps = app credentials and subscriptions). Do NOT use the production "API Store" button on the portal's top right; it needs a different login.

## 2. One-time setup that worked (VERIFIED)
1. Create developer account on the sandbox portal, then **My apps > Create new app**.
2. **Edit the app and add OAuth Redirect URL `https://localhost/`** (without it the consent page fails with `invalid_request: missing redirect_uri`).
3. Subscribe the app to **B2B-APIs-Product** (plan "BOC B2B Plan") and **PSD2-AISP-PISP-Product** (plan "BOC AISP PISP Plan").
4. Client ID and secret come from the app's Credentials panel. The secret is shown once.

## 3. Two token types (VERIFIED)
| Token | How | Used for |
|---|---|---|
| Client-credentials | `POST {base}/oauth2/token`, form: `grant_type=client_credentials`, `client_id`, `client_secret`, `scope=TPPOAuth2Security` | Create subscription, **accounts, statements, initiate payment, B2B mass payments**. Valid 3600 s. |
| User (authorization_code) | same endpoint, `grant_type=authorization_code`, `code`, `scope=UserOAuth2Security`, `redirect_uri=https://localhost/` | Activate subscription (PATCH) and **execute a single payment**. The user token gave **403** on `GET /v1/accounts`. |

## 4. Consent flow (account access) (VERIFIED)
1. `POST {base}/v1/subscriptions` (client token) with body:
   `{"accounts":{"transactionHistory":true,"balance":true,"details":true,"checkFundsAvailability":true},"payments":{"limit":99999999,"currency":"EUR","amount":999999999}}`
   Headers: `Authorization: Bearer <client token>`, `Content-Type: application/json`, `timeStamp: <epoch>`, `journeyId: <uuid>`. Returns 201, status `PENDING`, a `subscriptionId`.
2. Open in a browser: `{base}/oauth2/authorize?response_type=code&redirect_uri=https://localhost/&scope=UserOAuth2Security&client_id=<ID>&subscriptionid=<subId>`
3. Log in **username `999999`, passcode `112233`** (documented in the BoC PDF). Tick the accounts, click Submit. An **OTP box then appears: `123456` works** (NOT documented; found by trying).
4. Browser lands on `https://localhost/?code=...` ("site can't be reached" is expected). Copy the code; it is single-use and short-lived.
5. Exchange the code for a user token (section 3), then `GET {base}/v1/subscriptions/{subId}` and `PATCH` the same body (JSON as above) with the user token. Result: status `ACTV`, six accounts selected. Subscription lasts about 90 days from creation (our end date 24/02/2027).

Quirks:
- The login page may pop up a `forward:login` / "Open xdg-open" dialog. Click **Cancel** (never "Always allow").
- **Do not reload or go back** during consent. A reload left the subscription stuck in `INPROGRESS` with no buttons; create a new subscription instead.
- Our active subscription: `Subid000001-1795726052077` (sandbox only).

## 5. Accounts and statements (VERIFIED)
- `GET {base}/v1/accounts` with headers: client token, `subscriptionId`, `journeyId`, `timeStamp`. Returns six seeded accounts (fixed sandbox data), each with IBAN and type:
  | accountId | Owner | Type |
  |---|---|---|
  | 351012345671 | ANDREAS MICHAEL | CURRENT (balance 50,000.00 EUR) |
  | 351092345672 | DEMETRIS KOSTA | CARD |
  | 351012345673 | GEORGE ANDREOU | SAVINGS |
  | 351012345674 | CHRISTOS SAVVA | 30d NOTICE |
  | 351012345675 | ANDREAS MICHAEL | Loan |
  | 351092345676 | DEMETRIS KOSTA | (see portal) |
- `GET {base}/v1/accounts/{id}/statement?startDate=dd/mm/yyyy&endDate=dd/mm/yyyy&maxCount=10` returns transactions. Before our test payment the 2024-2026 statement for 351012345671 was empty.

## 6. Single payment (SCA redirect flow) (VERIFIED end to end)
1. **Sign** the payload: `POST .../jwssignverifyapi/sign`, header `Content-Type: application/json` and **`tppId: singpaymentdata`** (without `tppId` the helper returns 500 "Private key 'undefined'..."). Body:
   `{"debtor":{"bankId":"","accountId":"351012345671"},"creditor":{"bankId":"BCYPCY2N","accountId":"351012345673"},"transactionAmount":{"amount":10,"currency":"EUR"},"paymentDetails":"INV-2026-0042 test payment"}`
   Response: `{"payload":"<base64>","signatures":[...]}`.
2. **Initiate:** `POST {base}/v1/payments/initiate` (client token) with the signed JSON as body. Extra headers: `customerDevice`, `customerIP`, `customerSessionId`, `loginTimeStamp`, `journeyId`, `timeStamp`. Result 201: `{"authCodeNeeded":true,"payment":{"paymentId":"...","charges":[...]}}`.
3. **Payer approves in browser:** `{base}/oauth2/authorize?response_type=code&redirect_uri=https://localhost/&scope=UserOAuth2Security&client_id=<ID>&paymentid=<paymentId>`. Screen shows From, To, amount, charges, execution date and **Details = our `paymentDetails` text**. Log in 999999/112233, OTP 123456. Redirects to `localhost/?code=...`.
4. Exchange the code (user token), then **execute:** `POST {base}/v1/payments/{paymentId}/execute` with the user token. Result 200: `{"code":"CPLT","description":["...successfully posted in bank systems"],"refNumber":"<uuid>"}`.
5. **Statements show the text we sent.** Payer account: DEBIT 10 EUR, payee account: CREDIT 10 EUR, `description` = `INV-2026-0042 test payment`. So **`paymentDetails` is our reference channel for matching.**

Consequences: there is **no payment link** in the API. A "pay link" must be our own page that initiates a payment and redirects to the bank approval screen. Every single payment needs a human with login + OTP. No autonomous payments.

## 7. B2B mass payments (VERIFIED create and status; not authorised)
Spec: `reference/boc-api/B2B-Payments-API-V1.1-cc63.json`. Endpoints (DOCUMENTED): `POST/GET /v1/massPayments`, `POST/GET /v1/payments/groupPayments` (payroll), `DELETE /v1/b2bPayments/{paymentId}` (cancel an authorised payment), `GET /v1/groupAndMassPayments/healthCheck`, `GET /v1/utilityBillCompanies`.
Status codes (DOCUMENTED): `CPLT | RJCT | PDNG | AUTH`; each payment can carry `errorDescription`. Status query filters: `filename`, `endToEndId`, `transactionDate`.

What we ran (VERIFIED):
- Sign (same helper, **with `tppId: singpaymentdata`**) a body like:
  `{"filename":"RunTest1","numberOfTransactions":3,"massPayments":[{"debtor":{"bankId":"BCYPCY2N","accountId":"351012345671"},"massPaymentCreditor":{"bankId":"BCYPCY2N","accountId":"351012345673"},"chargesPaidBy":"DEBTOR","chargesAccount":{"bankId":"BCYPCY2N","accountId":"351012345671"},"amount":{"amount":5,"currency":"EUR"},"description":{"line1":"INV-2026-0101","line2":"PaymentRunTest","line3":"","line4":""},"endToEndId":"E2E-0001","executionDate":"26/11/2026","valueDate":"26/11/2026"}, ...]}`
- `POST {base}/v1/massPayments` with the signed JSON as body, **client token** plus headers `originUserId: 999999`, `subscriptionId`, `journeyId`, `timeStamp`, `lang: en`. Result 200 (empty body).
- `GET {base}/v1/massPayments?filename=RunTest1` returns counts (3 valid, 0 invalid, total 21) and each payment with its own `paymentId` and status **`PDNG`**.
- The docs say a signatory later authorises the batch on the 1Bank "Pending for Authorization" page. We could not do that in the sandbox, so **we have not seen `AUTH` or `CPLT` for a batch.**

**Bad-batch test (VERIFIED):** a batch with a nonexistent creditor account (`999999999999`), a zero amount, and a reused `endToEndId` was accepted as 3 valid payments, all `PDNG` with "SUCESS" and no `errorDescription`. The **sandbox does not validate these**; production may. So our own pre-payment checks matter, and we must not claim the real bank lacks them.

Test batches `RunTest1` and `RunTest2` remain pending in the sandbox. Don't reuse those filenames.

## 8. Not tested / unknown
- Moving a batch from `PDNG` to `AUTH`/`CPLT` in the sandbox.
- Partial payments, duplicate `paymentDetails` handling, high-volume behaviour, rate limits.
- Group/payroll payments and the `groupPayments` status call.
- Jinius (docs name six setup guides on business.jinius.com.cy/support, no public API page found; help centre returned 403). Nokia IOC, JCC, IBM tools. Nothing tested.
- Any production behaviour. Production needs eIDAS certificates for PSD2 TPPs; B2B access is arranged through a bank relationship officer.

## 9. Evidence table
| Capability | Documentation | Access | Test | Result | Remaining uncertainty | Fallback |
|---|---|---|---|---|---|---|
| Token | PDF + spec | VERIFIED | client creds | 200, 3600 s | none | n/a |
| Consent / subscription | PDF | VERIFIED | full flow | `ACTV`, 6 accounts | OTP undocumented (123456) | n/a |
| Accounts / statements | PDF | VERIFIED | list + statement | 200, reference visible | seeded data only | n/a |
| Single payment + SCA | PDF | VERIFIED | initiate, approve, execute | `CPLT`, `refNumber` | each payment needs a human | mock approval |
| Payment reference | PDF (field) | VERIFIED | statement read | `paymentDetails` = `description` | length/format limits | n/a |
| Pay link | not offered | n/a | n/a | build our own page | n/a | own page |
| B2B mass payments | OpenAPI + samples | VERIFIED create/status | 2 batches | `PDNG` | cannot authorise | show pending state |
| Batch validation | n/a | VERIFIED | bad batch | sandbox accepts bad data | production rules unknown | our own checks |
| Jinius | titles only | UNVERIFIED | none | n/a | no API page found | skip or mock |
| Lending / financing | none anywhere | n/a | n/a | n/a | n/a | roadmap slide only |

Sources: `reference/boc-api/BoC-APIC-Portals-Documentation.pdf`, `reference/boc-api/B2B-Payments-API-V1.1-cc63.json`, BoC "Sandbox samples" Postman collection (linked from the developer portal's test docs), tests run by Claude Code on 26 Nov 2026.
