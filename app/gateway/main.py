import json
import os
import re
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from mcp.server.transport_security import TransportSecuritySettings
from mcp_server.server import create_server as create_mcp_server
from pydantic import BaseModel

from gateway import seed
from gateway.activity import ActivityLog
from gateway.activity import router as activity_router
from gateway.auth import DEMO_AGENT_ID, DEMO_OWNER_ID, Actor
from gateway.boc.attempts import AttemptRepository
from gateway.boc.client import BocClient
from gateway.boc.routes import router as bank_router
from gateway.db import init_schema
from gateway.guard.payments import InvoiceGuard
from gateway.guard.routes import router as guard_router
from gateway.guard.scam import ScamList, load_flag_secret
from gateway.identity import Identity
from gateway.identity import router as identity_router
from gateway.invoices.repository import InvoiceRepository
from gateway.proposals import router as proposals_router
from gateway.remote_mcp import CURRENT_TOKEN, PublicSurface, RemoteMcp
from gateway.invoices.routes import router as invoice_router
from gateway.purchases import PurchaseRepository
from gateway.purchases.routes import router as proposal_router
from gateway.suppliers import SupplierRepository
from gateway.suppliers import router as supplier_router

WEB_DIR = Path(__file__).parent / "web" / "static"


def _env_flag(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in {"1", "true", "yes"}


AGENT_TOKEN_SHAPE = re.compile(r"eag_[A-Za-z0-9_-]{32,}")


def _provisioned_agents_from_env() -> dict[str, str]:
    """ENTOLI_PROVISIONED_AGENTS = {"eag_<32+ chars>": "<owner_id>"}: fixed connector tokens for a hosted copy."""
    raw = os.getenv("ENTOLI_PROVISIONED_AGENTS")
    if not raw:
        return {}
    try:
        tokens = json.loads(raw)
    except ValueError:
        raise ValueError("ENTOLI_PROVISIONED_AGENTS must be a JSON object of {token: owner_id}.") from None
    if not isinstance(tokens, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in tokens.items()):
        raise ValueError("ENTOLI_PROVISIONED_AGENTS must be a JSON object of {token: owner_id}.")
    if not all(AGENT_TOKEN_SHAPE.fullmatch(token) for token in tokens):
        raise ValueError("Each provisioned token must look like eag_ followed by at least 32 URL-safe characters.")
    return tokens


def _owner_tokens_from_env() -> dict[str, str]:
    raw = os.getenv("ENTOLI_OWNER_TOKENS")
    if not raw:
        return {}
    try:
        tokens = json.loads(raw)
    except ValueError:
        raise ValueError("ENTOLI_OWNER_TOKENS must be a JSON object of {token: owner_id}.") from None
    if not isinstance(tokens, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in tokens.items()):
        raise ValueError("ENTOLI_OWNER_TOKENS must be a JSON object of {token: owner_id}.")
    return tokens


def create_app(
    *,
    db_path: Path | str | None = None,
    owner_token: str | None = None,
    agent_token: str | None = None,
    boc_client: BocClient | None = None,
    demo_recipient_account_id: str | None = None,
    owner_tokens: dict[str, str] | None = None,
    seed_demo: bool | None = None,
    stage_demo: bool | None = None,
    demo_login: bool | None = None,
    flag_secret: bytes | None = None,
    allow_remote_ui: bool | None = None,
    public_url: str | None = None,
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
    init_schema(path)
    data_dir = path.parent

    identity = Identity(path, {**_owner_tokens_from_env(), **(owner_tokens or {})})
    seed.seed_owners(identity)
    for configured_owner in identity.owner_tokens.values():
        if not identity.owner_exists(configured_owner):
            raise ValueError(f"ENTOLI_OWNER_TOKENS names an unknown business: {configured_owner}")
    for connector_token, connector_owner in _provisioned_agents_from_env().items():
        if not identity.owner_exists(connector_owner):
            raise ValueError(f"ENTOLI_PROVISIONED_AGENTS names an unknown business: {connector_owner}")
        identity.provision_agent(connector_owner, connector_token)
    demo_login = _env_flag("ENTOLI_DEMO_LOGIN") if demo_login is None else demo_login
    demo_tokens: dict[str, str] = {}
    if demo_login:  # hackathon only: lets the sign-in screen pick a demo business without pasting a token
        for owner in identity.owners():
            demo_tokens[owner["owner_id"]] = "eow_" + secrets.token_urlsafe(24)
            identity.add_owner_token(demo_tokens[owner["owner_id"]], owner["owner_id"])
    suppliers = SupplierRepository(path)
    invoices = InvoiceRepository(path, data_dir / "files")
    scam = ScamList(path, flag_secret or load_flag_secret(path))
    activity = ActivityLog(path)
    if _env_flag("ENTOLI_SEED_DEMO") if seed_demo is None else seed_demo:
        seed.seed_demo(suppliers=suppliers, invoices=invoices, scam=scam, data_dir=data_dir,
                       with_invoices=os.getenv("ENTOLI_SEED_INVOICES", "1") != "0")
    guard = InvoiceGuard(path, invoices=invoices, suppliers=suppliers, scam=scam, identity=identity,
                         activity=activity, attempts=attempts)
    if _env_flag("ENTOLI_STAGE_DEMO") if stage_demo is None else stage_demo:
        seed.stage_proposals(guard=guard, invoices=invoices, identity=identity)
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
        async with mcp_app.router.lifespan_context(mcp_app):
            async with bank_lifespan(app):
                yield

    @asynccontextmanager
    async def bank_lifespan(app: FastAPI):
        # The bank client needs only the bank settings. The hotel demo recipient is unrelated to it.
        if boc_client is None and all(bank_config.values()):
            callback = urlsplit(bank_config["redirect_uri"])
            if callback.path != "/v1/bank/callback" or callback.query:
                raise ValueError("BOC_REDIRECT_URI must point to Entoli's /v1/bank/callback route.")
            with httpx.Client(timeout=15.0) as client:
                app.state.boc_client = BocClient(client, **bank_config)
                yield
        else:
            yield

    mcp_holder: dict = {}
    mcp_server = create_mcp_server(
        gateway_url="http://localhost", token_provider=CURRENT_TOKEN.get, remote=True,
        public_url=lambda: mcp_holder["app"].state.owner_url,  # the owner opens this in their own browser
        transport=httpx.ASGITransport(app=lambda *a, **k: mcp_holder["app"](*a, **k)),
    )
    mcp_app = mcp_server.streamable_http_app(
        streamable_http_path="/", stateless_http=True, json_response=True,
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )
    app = FastAPI(title="Entoli", lifespan=lifespan)
    mcp_holder["app"] = app
    app.state.boc_client = boc_client
    app.state.attempts = attempts
    app.state.purchases = purchases
    app.state.identity = identity
    app.state.suppliers = suppliers
    app.state.invoices = invoices
    app.state.activity = activity
    app.state.invoice_guard = guard
    app.state.scam = scam
    app.state.web_enabled = WEB_DIR.is_dir()
    app.state.pdf_link_key = secrets.token_bytes(32)  # signs the short-lived links that open an invoice PDF in a tab
    app.state.public_url = (public_url or os.getenv("ENTOLI_PUBLIC_URL") or "").rstrip("/") or None
    # Where the owner's browser reaches Entoli. Approval links point here; the bank returns the browser here too.
    app.state.owner_url = (os.getenv("ENTOLI_OWNER_URL") or "http://localhost:8000").rstrip("/")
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
        if request.url.path.startswith("/v1/"):
            response.headers["Cache-Control"] = "no-store"
            response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/v1/config", include_in_schema=False)
    def config() -> dict:
        return {"public_url": app.state.public_url}

    app.include_router(proposals_router)
    app.include_router(guard_router)  # before the legacy router: GET /v1/payments (list) lives here
    app.include_router(proposal_router)
    app.include_router(bank_router)
    app.include_router(identity_router)
    app.include_router(supplier_router)
    app.include_router(invoice_router)
    app.include_router(activity_router)

    if demo_login:
        class DemoLogin(BaseModel):
            owner_id: str

        @app.get("/v1/demo/businesses", tags=["demo"])
        def demo_businesses() -> dict:
            return {"businesses": identity.owners()}

        @app.post("/v1/demo/login", tags=["demo"])
        def demo_sign_in(body: DemoLogin) -> dict:
            token = demo_tokens.get(body.owner_id)
            if token is None:
                raise HTTPException(404, "Unknown business.")
            return {"token": token, "owner_id": body.owner_id}

    # Outermost last: the surface guard runs first, then the connector, then the normal routes.
    app.add_middleware(RemoteMcp, mcp_app=mcp_app, identity=identity)
    app.add_middleware(
        PublicSurface,
        allow_remote_ui=_env_flag("ENTOLI_ALLOW_REMOTE_UI") if allow_remote_ui is None else allow_remote_ui,
    )

    if WEB_DIR.is_dir():
        @app.get("/", include_in_schema=False)
        def home() -> RedirectResponse:
            return RedirectResponse("/app/")

        app.mount("/app", StaticFiles(directory=WEB_DIR, html=True), name="web")
    return app
