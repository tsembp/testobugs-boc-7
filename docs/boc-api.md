# Bank of Cyprus sandbox integration

Updated 27 November 2026. **Manual sandbox verification** means the team observed the result on 26 November using direct requests and a browser. **Documented** means it appears in a BoC source or the downloaded collection. **Open** means Entoli needs a fresh sandbox check.

## Integration scope and sources

The current [personal-checkout MVP](product-spec.md) uses **PSD2 Payment Initiation (PIS)** for one bank transfer. Entoli prepares and classifies a proposal, the customer authenticates and approves with BoC, and Entoli completes and records the transfer. The hotel quote and merchant confirmation are synthetic for the demo.

- [BoC registration and onboarding](https://developer.bankofcyprus.com/docs/how-to-register-to-api-store)
- [BoC access, app registration, and API flows](https://developer.bankofcyprus.com/docs/how-to-access-and-call-our-apis)
- [BoC sandbox request examples](https://developer.bankofcyprus.com/docs/how-to-test-our-apis)
- [BoC API catalogue](https://developer.bankofcyprus.com/node/)
- [Team sandbox test notes](../notes/findings/boc-sandbox-findings.md)
- [Local bank PDF](../reference/boc-api/BoC-APIC-Portals-Documentation.pdf) and [B2B OpenAPI](../reference/boc-api/B2B-Payments-API-V1.1-cc63.json)

## Sandbox setup

| Item | Value or action |
|---|---|
| Developer portal | [BoC sandbox](https://sandbox.bankofcyprus.com). Use **My Apps** to register an application and edit its OAuth redirect URI. |
| PSD2 API base | `https://sandbox-apis.bankofcyprus.com/df-boc-org-sb/sb/psd2` |
| Signing helper | `https://sandbox-apis.bankofcyprus.com/df-boc-org-sb/sb/jwssignverifyapi/sign`. This is a separate sandbox path. |
| Product subscription | The team used **PSD2-AISP-PISP-Product**, plan **BOC AISP PISP Plan**. Use a sandbox plan that includes Payment Initiation. The team added **B2B-APIs-Product** for earlier batch work. |
| Local credential variables | `boc_sandbox_client_id` and `boc_sandbox_secret`. The portal shows the app secret at creation. The backend reads credentials from its environment. |
| Redirect URI | The team confirmed two registered URIs: `https://localhost/` for the earlier manual test and `http://localhost:8000/v1/bank/callback` for the Entoli app. The Entoli app callback completed a live transfer after the redirect URI was sent literally in its authorize URL. |

The app's API product subscription is separate from a user's account-consent `subscriptionId`. The BoC access guide identifies the latter for Accounts and B2B. The first single-transfer test used per-payment approval and worked without a `subscriptionId` header for initiation and execution. The production PSD2 onboarding guidance describes QSeal/QWAC certificates for authorized TPPs and app-side signing. Use sandbox endpoints only for this project.

## Token roles

Both token requests use `POST {base}/oauth2/token` with `Content-Type: application/x-www-form-urlencoded` and form fields `client_id` and `client_secret`.

| Token | Additional form fields | Verified use |
|---|---|---|
| App token | `grant_type=client_credentials`, `scope=TPPOAuth2Security` | Initiate a single payment, create account consent, read accounts/statements, and create/query B2B batches. The earlier token response had `expires_in: 3600`. Use the returned expiry. |
| User token | `grant_type=authorization_code`, `scope=UserOAuth2Security`, `code`, plus the same `redirect_uri` used for authorization | Execute the approved single payment or activate account consent. The previous account list request with this token received `403`. |

Keep the two token roles distinct. Do not put client secrets in URLs. Use a form encoder for token exchange and a query encoder for the bank's browser URL.

## Single payment sequence

### 1. Sign the checked transfer

Send the exact frozen payment to the signing helper with **`tppId: singpaymentdata`** and JSON content type. The helper returned an undefined-key error when the team omitted that header. Example field shape with placeholders:

```json
{
  "debtor": {"bankId": "", "accountId": "<seeded sandbox payer account ID>"},
  "creditor": {"bankId": "BCYPCY2N", "accountId": "<seeded sandbox recipient account ID>"},
  "transactionAmount": {"amount": 180, "currency": "EUR"},
  "paymentDetails": "ENTOLI-HOTEL-001"
}
```

Entoli keeps money in cents and converts to an exact bank amount in EUR major units. The manually verified transfer used seeded BoC account IDs. A traveller's external merchant IBAN-to-bank mapping is outside the verified fixture. Keep the payment reference opaque and short. The team observed that `paymentDetails` appears in the approval screen and as the statement `description` on both sides of the transfer.

The helper returns a JWS JSON envelope with `payload` and `signatures`. Treat it as sensitive. Use the returned JSON as the initiation body.

### 2. Initiate with the app token

Call `POST {base}/v1/payments/initiate` with the app token as Bearer authorization, JSON content type, and the signed envelope. The verified request included `journeyId`, `timeStamp`, `customerDevice`, `customerIP`, `customerSessionId`, and `loginTimeStamp`. The collection also enables `lang`.

The team received HTTP `201` with `authCodeNeeded: true` and `payment.paymentId`. The collection's saved example uses HTTP `200`. Validate the successful response and required fields. Save the ID against the original proposal before giving the URL to the customer. `payment.charges` may carry separate bank charges. The individual demo expects `authCodeNeeded: true`. Treat a different response as an open provider case and keep the approval gate in place.

### 3. Open bank approval in the browser

Build `{base}/oauth2/authorize` with these query parameters:

| Parameter | Value |
|---|---|
| `response_type` | `code` |
| `redirect_uri` | Exact registered callback URI |
| `scope` | `UserOAuth2Security` |
| `client_id` | Sandbox app client ID |
| `paymentid` | The saved BoC payment ID from initiation |
| `state` | Entoli's one-time browser correlation value, subject to the [callback verification](#callback-readiness) below |

BoC handles user login, transfer review, and OTP. The bank returns a temporary OAuth code in the redirect query. The OTP stays on the bank page. Do not automate the login or bring it into Entoli. The manual team test occasionally displayed a `forward:login` external-app prompt. The tester cancelled it and continued in the browser.

### 4. Exchange and execute

Validate the return, exchange its code for a user token using the token form above, then call `POST {base}/v1/payments/{paymentId}/execute` with that user token. Use the payment ID stored before the redirect. The documented request uses Bearer authorization, JSON content type, `journeyId`, and `timeStamp`. The collection supplies an empty JSON object for the body.

The team observed HTTP `200` with body `code: CPLT` and `refNumber`. Store the safe result and bank reference. Authorization return, HTTP success, and bank completion are separate pieces of evidence. Mark completed on bank-confirmed completion.

## Callback readiness

The previous manual authorization-code exchange succeeded. On 27 November, Entoli initiated an EUR 180 transfer and BoC displayed a separate EUR 10 charge. The browser returned to the registered localhost callback with `state` and `error=badstate`, and no authorization code. No execution request ran in that rehearsal. The provider's reason remains open.

A fresh EUR 10 authorization-only control matched the documented redirect and parameter list, using `https://localhost/` and omitting Entoli's app-generated `state`. Its launcher still percent-encoded the redirect URI, so it differed from the earlier successful manual request. After the tester entered the sandbox OTP, BoC redirected to `https://localhost/?error=badstate`. The diagnostic stopped at the redirect. Neither the HTTP callback URL nor the presence of Entoli's `state` is necessary to reproduce the failure. Another participant reported the same sandbox error on account consent, a separate workflow that shares browser authorization. The cause remains unverified.

Entoli now recognizes a BoC `badstate` return when OAuth state and the browser session match the saved attempt. It records `FAILED` with `BANK_BAD_STATE` and skips token exchange and execution. An unbound return is rejected before it changes the attempt.

A fresh EUR 180 Entoli sandbox rehearsal on 27 November 2026 at 21:24 EET reached the registered application callback. BoC returned the matching OAuth state with `error=badstate` and no authorization code. Entoli accepted the browser binding, returned HTTP 303 to its clean result URL, and stored one attempt as `FAILED` with `BANK_BAD_STATE`. The rehearsal made no execution call and saved no bank completion reference. This was the result with the percent-encoded redirect URI.

### Successful literal-redirect test

On 27 November 2026 at 21:37 EET, a fresh EUR 180 sandbox payment through Entoli completed with `CPLT`. The sole deliberate request change was to send the registered `http://localhost:8000/v1/bank/callback` as literal text in the browser authorization URL. BoC returned a valid authorization code and matching OAuth state. Entoli validated the browser session, exchanged the code, executed the transfer, and saved the bank reference. The token request still uses ordinary form encoding.

The compatibility rule is limited to the exact verified localhost URI in the BoC sandbox authorize URL. Keep OAuth state and browser-session validation. Other callback URIs and cases of `badstate` require their own evidence.

For callback verification:

1. Use `http://localhost:8000/v1/bank/callback` for the local app. The owner confirmed it is registered alongside `https://localhost/`. A missing redirect URI caused `invalid_request: missing redirect_uri` during the earlier test. Use the same URI in the authorization request and token exchange.
2. For the verified URI, preserve the literal browser URL form and include OAuth state. Its valid round trip is verified. Revalidate if changing the callback configuration. PKCE support is still unverified.
3. Bind a one-time expiring state value to the original owner session, proposal, and bank payment ID. Verify and consume it before accepting the callback. Add PKCE when supported and validated. Use the saved payment ID and keep authorization codes out of request logs. See [OAuth security best practice](https://www.rfc-editor.org/rfc/rfc9700.html#section-2.1).
4. If state is unavailable, use a supported provider mechanism that supplies equivalent session binding and CSRF protection before enabling automated execution. For rehearsal, a developer can reuse the earlier **manual sandbox code exchange** as a labelled fallback.
5. Test replay, cancel, expiry, and ambiguous response handling. Preserve the original attempt on uncertainty. Use a verified bank lookup or review before retrying.

## What the downloaded Postman files add

The downloads inspected on 27 November were `BoC-Sandbox-PSD2.postman_collection.json` and `BoC-Sandbox.postman_environment.json`. They are local working references. The collection contains 31 requests. Use its **Auth (OAuth2)** and **Payments (PIS)** folders for the first implementation.

- The inspected environment had blank client credential and stored-token fields. Its redirect used the placeholder domain `example.com`. Configure it locally with the sandbox app's registered URI. The collection's exchange request omits `redirect_uri`; our successful manual exchange supplied the matching value.
- The collection inherits an app token for initiation and overrides it with a user token on execution. The single-payment `subscriptionId` header and credential query parameters are disabled there. Keep secrets in the token endpoint's form.
- The collection includes `GET /v1/payments/{paymentId}`, `GET /v1/payments/{paymentId}/status`, and cancellation. The saved status response has a nested `status` with `code`, `description`, and `refNumber`, plus `totalDebitAmount`. Treat both contract details and token expectations as **open** until run in our sandbox. They could support post-timeout reconciliation.
- The collection's extra requests cover funds confirmation, account payments, utility bill companies, standing orders, and file uploads. They are useful references for later work and were outside the team's verified personal flow.
- Keep populated Postman environments and captured live responses local. Configure scripts and logging to redact credentials, tokens, redirect codes, and signed bodies.

## Earlier work for later integrations

The account-consent sequence uses `journeyId` and `timeStamp` on the API requests. It went from `PENDING` to `ACTV`. Refreshing the browser during one consent session left it in `INPROGRESS`; a new subscription was needed in that test. The access guide says 180 days, while the prior sandbox record had an expiry about 90 days out. Read the returned value.

The verified B2B batch request included `originUserId`, `subscriptionId`, `journeyId`, `timeStamp`, and `lang`. The signed input carried `filename`, `numberOfTransactions`, and `massPayments`. Individual rows had a debtor, `massPaymentCreditor`, amount and currency, charges information, `description.line1` for the invoice reference, `endToEndId`, and execution and value dates. The status API supports filtering by filename, reference, or transaction date in the OpenAPI. See the historical test notes before implementing that flow.

| API or capability | Evidence and constraints |
|---|---|
| Account consent | Manually verified `POST /v1/subscriptions`, browser approval with `subscriptionid`, code exchange, and GET/PATCH activation to `ACTV`. The create request includes account-permission and payment-limit objects. Use the approved attributes and selected accounts for activation. Portal examples and the prior sandbox run differ on duration. Use the returned expiry and check status. |
| Accounts and statements | Manually verified `GET /v1/accounts` and `GET /v1/accounts/{id}/statement` with app token and `subscriptionId`. Six seeded accounts were returned in the prior test. Statement filters were `startDate`, `endDate` in day/month/year format, and `maxCount`. Account details and balance also appear in the collection. |
| Bulk B2B | Manually verified sign, `POST /v1/massPayments`, then `GET /v1/massPayments?filename=...`. Uses the app token and account consent. The POST returned HTTP 200 with an empty body. Status returned individual payment IDs and `PDNG`, pending signatory approval. Batch authorization to `AUTH` or `CPLT` remains unverified in the sandbox. |
| Batch validation | The sandbox accepted test items with a zero amount, a nonexistent creditor account, and a reused `endToEndId`. Use Entoli's own checks. This observation is limited to the sandbox. Persist unique filenames and per-item references. The [B2B OpenAPI](../reference/boc-api/B2B-Payments-API-V1.1-cc63.json) also documents group payments, status, and utilities. |
| Jinius | Registration reached the final validation screen but API access remains unverified. See [Jinius findings](../notes/findings/jinius-findings.md). |

Open capabilities also include live merchant tender support, production access, real booking confirmation, partial payments, duplicate reference handling at the bank, and rate limits. Record new evidence in the [handoff](implementation.md).
