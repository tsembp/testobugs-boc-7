@AGENTS.md

## Claude Code specifics
- Use `notes/findings/boc-sandbox-findings.md` as the source of truth for BoC calls; run requests with curl or scripts that read variables from the environment and print only status codes and redacted results.
- Never print tokens, client secrets, OTP codes from a user's screen, or the contents of `.env`.
- Plan-heavy or multi-step work: propose the plan in a few lines and wait for a go before editing files outside `app/`.
- When a fact depends on a source we have not read (DANAI, fraud statistics, competitors, Jinius), say it is unverified instead of filling the gap.
