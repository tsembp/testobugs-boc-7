import os
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from gateway.auth import DEMO_AGENT_ID, DEMO_OWNER_ID, Actor
from gateway.boc.attempts import AttemptRepository
from gateway.boc.client import BocClient
from gateway.boc.routes import router as bank_router
from gateway.purchases import PurchaseRepository
from gateway.purchases.routes import router as proposal_router


def create_app(
    *,
    db_path: Path | str | None = None,
    owner_token: str | None = None,
    agent_token: str | None = None,
    boc_client: BocClient | None = None,
    demo_recipient_account_id: str | None = None,
) -> FastAPI:
    path = Path(db_path or os.getenv("ENTOLI_DB_PATH", ".entoli/payments.sqlite3"))
    path.parent.mkdir(parents=True, exist_ok=True)
    owner_token = owner_token or os.getenv("ENTOLI_OWNER_TOKEN")
    agent_token = agent_token or os.getenv("ENTOLI_AGENT_TOKEN")
    if owner_token and owner_token == agent_token:
        raise ValueError("Owner and agent tokens must be distinct.")
    demo_recipient_account_id = demo_recipient_account_id or os.getenv("ENTOLI_DEMO_RECIPIENT_ACCOUNT_ID")
    attempts = AttemptRepository(path)
    purchases = PurchaseRepository(path, has_payment_attempt=attempts.has_conflict)
    if demo_recipient_account_id:
        purchases.seed_demo(owner_id=DEMO_OWNER_ID, recipient_account_id=demo_recipient_account_id)
    else:
        purchases.seed_demo(owner_id=DEMO_OWNER_ID)

    bank_config = {
        "client_id": os.getenv("boc_sandbox_client_id"),
        "client_secret": os.getenv("boc_sandbox_secret"),
        "redirect_uri": os.getenv("BOC_REDIRECT_URI"),
        "debtor_account_id": os.getenv("BOC_SANDBOX_DEBTOR_ACCOUNT_ID"),
    }

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if boc_client is None and demo_recipient_account_id and all(bank_config.values()):
            callback = urlsplit(bank_config["redirect_uri"])
            if callback.path != "/v1/bank/callback" or callback.query:
                raise ValueError("BOC_REDIRECT_URI must point to Entoli's /v1/bank/callback route.")
            with httpx.Client(timeout=15.0) as client:
                app.state.boc_client = BocClient(client, **bank_config)
                yield
        else:
            yield

    app = FastAPI(title="Entoli", lifespan=lifespan)
    app.state.boc_client = boc_client
    app.state.attempts = attempts
    app.state.purchases = purchases
    app.state.actor_tokens = tuple(
        (value.encode(), actor)
        for value, actor in (
            (owner_token, Actor(DEMO_OWNER_ID)),
            (agent_token, Actor(DEMO_OWNER_ID, DEMO_AGENT_ID)),
        )
        if value
    )

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request: Request, error: RequestValidationError):
        issues = [{key: issue[key] for key in ("loc", "msg", "type")} for issue in error.errors()]
        return JSONResponse(status_code=422, content={"detail": issues})

    @app.middleware("http")
    async def private_payment_responses(request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith(("/v1/payments", "/v1/bank/")):
            response.headers["Cache-Control"] = "no-store"
            response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(proposal_router)
    app.include_router(bank_router)
    return app
