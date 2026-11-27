# BoC Fintech Hackathon 7.0: team workspace
Nicosia, 27–29 Nov 2026 · Finals Sun 29 Nov 16:30–19:30 (IDEA Innovation Center) · F1 needs form due Fri 27 Nov 19:00 · F2 final proposal Sun 14:00–15:00 · Stop coding Sun 15:30.
Last updated: Thu 26 Nov 2026, late.

## Where we are
- **Project (proposed, not yet formally chosen):** a safety layer between AI assistants and Bank of Cyprus. AI prepares supplier payments, rules check every one for scams and mistakes, risky ones are held, the owner approves once in the bank. Working names: **Entoli** (story and agent gateway) built on **Payment Run Guard** (the checks and batch flow).
- **Fallback:** Collecta NARROW (AI accounts-receivable assistant).
- **BoC sandbox:** token, consent, accounts, statements, single payment with approval, and B2B batch creation all work. Details in `notes/findings/boc-sandbox-findings.md`.
- **Jinius:** registration on the integration environment is blocked at the last step; we asked in Slack `#jinius`. Nothing depends on it. See `notes/findings/jinius-findings.md`.
- **Official scoring:** Technology/Integration 40%, Impact/Business 40%, Innovation 20% (each 1–5).

## Map
| Path | What |
|---|---|
| `notes/ideas/entoli-plan.md` | Entoli plan (story, architecture, demo, pitch) |
| `notes/ideas/payment-run-guard.md` | Payment Run Guard brief (core product, scope, plan) |
| `notes/ideas/collecta-narrow.md` | Fallback idea (Collecta NARROW) |
| `notes/ideas/collecta-context.md` | Old full Collecta idea, for reference |
| `notes/findings/boc-sandbox-findings.md` | **Start here for API work:** verified requests, quirks, OTP, test accounts |
| `notes/findings/jinius-findings.md` | Jinius status, registration steps, open questions |
| `notes/research/` | (empty) fraud evidence, competitor checks |
| `reference/boc-api/` | BoC API guide PDF, B2B OpenAPI file (third-party material) |
| `reference/event/` | Open Day, IBM and Smart Nicosia PDFs |
| `scratch/` | Throwaway files (fake Jinius test documents). Never commit. |
| `app/` | **The project code.** Only this folder goes into the public repo. |

## Rules
- **Secrets:** `.env` holds `boc_sandbox_client_id` and `boc_sandbox_secret`. Never commit or paste them.
- **Public repo:** the organisers require hackathon code, mockups and designs to be public under CC BY-SA 4.0. Put only `app/` there. Keep `notes/`, `reference/` and `scratch/` out (they are in `.gitignore`).
- **Labels:** in all notes, mark claims as VERIFIED, DOCUMENTED, UNVERIFIED, MOCKED or PLANNED. On stage, say which parts are live, sandbox, synthetic or mocked.
- **Sandbox only:** no real payments, no real customer data, no real ID documents in test sign-ups.

## Next steps
1. Fri before 19:00: submit the F1 form (BoC API mentor, Jinius API access, AI/security mentor, pitching).
2. Fri 19:30: mandatory mentoring. Ask the questions in `payment-run-guard.md` section 12.
3. Check `#jinius` for a reply; update `jinius-findings.md`.
4. Verify the Entoli plan's external claims (DANAI launch, Cyprus fraud statistics, competitors) before using them on stage.
5. Pick the final project name and start `app/`.
