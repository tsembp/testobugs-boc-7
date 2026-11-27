# Entoli agent guide

Entoli is TestoBugs, Team 9's project for BoC Fintech Hackathon 7.0. The first build is an individual checkout. A customer's AI agent proposes a hotel or ticket payment over MCP. Entoli checks it against confirmed customer intent and a trusted merchant quote. The customer authorizes an eligible bank transfer at Bank of Cyprus (BoC). The reference demo uses a synthetic hotel.

## Read before editing

1. [README](README.md) for the project map and current status.
2. [Product specification](docs/product-spec.md) for the user flow, demo scenarios, and scope.
3. [Backend specification](docs/backend-spec.md) for the shared API, rule decisions, data, and payment lifecycle.
4. [Implementation and handoff](docs/implementation.md) for task ownership, actual progress, and the next checkpoint.
5. [BoC sandbox integration](docs/boc-api.md) for bank work. Follow the evidence labels and consult the linked historical test notes when debugging.

The documents in `docs/` govern the personal-checkout implementation. The [batch-first design](notes/design/gateway-design.md) records the earlier business flow for later work.

## Workspace and stack

- `app/` contains application code. Use Python 3.12, FastAPI, SQLite, and `httpx` on the backend, with `uv` and `pytest` for development.
- The MCP adapter uses the Python SDK and local stdio first. It calls the gateway with agent permissions. The gateway runs without a language model.
- The planned frontend uses React, Vite, TypeScript, and Tailwind. It consumes the gateway API after the backend milestone.
- `docs/` is the working spec and handoff. `notes/` is historical research and evidence. `reference/` contains read-only third-party material. `scratch/` contains synthetic working files. Ask before moving files.
- The root GitHub repository is the private team workspace. The public hackathon submission scope is `app/`, under CC BY-SA 4.0. Use original project code and note dependency licences.

## Rules for agents

- Use BoC sandbox endpoints and synthetic data. Keep real customer data, real identity documents, real payments, and production BoC calls outside this project.
- Credentials come from the environment. Existing names are `boc_sandbox_client_id` and `boc_sandbox_secret`. Keep `.env`, passwords and OTPs, OAuth codes and tokens, signed payment bodies, and private keys out of commits, logs, responses, and handoff notes. Inspect `.env` only when a task requires its variable names, and expose names only.
- The agent can propose and read the status of its permitted payments. The gateway runs deterministic checks. The authenticated customer starts approval, and BoC handles the login and OTP. Keep bank credentials and token exchange in the backend.
- Distinguish manual sandbox tests, tests through Entoli, synthetic merchant data, mocks, and planned work. Verify endpoints, fields, and results against the sources.
- Ask before destructive actions, large refactors, new dependencies, or changes outside `app/` that the user has not authorized. Preserve teammates' changes.
- Work in small increments. Run the relevant checks and update [implementation and handoff](docs/implementation.md) with actual results and remaining work. Stop coding on Sunday 29 November at 15:30 in Nicosia.
