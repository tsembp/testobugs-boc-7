"""The AI connector: MCP over HTTP at /mcp, served by the same app.

An AI app connects with the agent token from the web app, either as `Authorization: Bearer eag_...` or inside the
URL (`/mcp/t/eag_...`) for apps such as claude.ai whose connector form has no header field. The token is checked on
every request, so switching a connection off stops it at once. Tools run as that agent through the same REST API.

A tunnel or public host reaches only /mcp and /health unless ALLOW_REMOTE_UI is set: the owner screens and the
bank approval stay on localhost.
"""

import re
from contextvars import ContextVar

CURRENT_TOKEN: ContextVar[str | None] = ContextVar("entoli_mcp_token", default=None)
MCP_PATH = re.compile(r"^/mcp(?:/t/(?P<token>[A-Za-z0-9_-]{8,128}))?/?$")
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", "[::1]"}


async def _reply(send, status: int, message: str, headers: list[tuple[bytes, bytes]] | None = None) -> None:
    body = ('{"detail":"%s"}' % message).encode()
    await send({"type": "http.response.start", "status": status, "headers": [
        (b"content-type", b"application/json"), (b"cache-control", b"no-store"),
        (b"content-length", str(len(body)).encode()), *(headers or [])]})
    await send({"type": "http.response.body", "body": body})


def _header(scope, name: bytes) -> str:
    return next((v.decode("latin-1") for k, v in scope["headers"] if k == name), "")


def _hostname(value: str) -> str:
    value = value.strip().lower()
    return value[: value.find("]") + 1] if value.startswith("[") else value.split(":")[0]


class PublicSurface:
    """Off localhost, expose only the connector and the health check."""

    def __init__(self, app, *, allow_remote_ui: bool) -> None:
        self.app = app
        self.allow_remote_ui = allow_remote_ui

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and not self.allow_remote_ui:
            host = _hostname(_header(scope, b"host"))
            path = scope["path"]
            if host not in LOOPBACK_HOSTS and not path.startswith("/mcp") and path != "/health":
                return await _reply(send, 404, "Not found.")
        await self.app(scope, receive, send)


class RemoteMcp:
    def __init__(self, app, *, mcp_app, identity) -> None:
        self.app = app
        self.mcp_app = mcp_app
        self.identity = identity

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/mcp"):
            return await self.app(scope, receive, send)
        match = MCP_PATH.match(scope["path"])
        if match is None:
            return await _reply(send, 404, "Not found.")
        token = match.group("token")
        if token is None:
            auth = _header(scope, b"authorization")
            token = auth[7:].strip() if auth.lower().startswith("bearer ") else None
        actor = self.identity.resolve(token) if token else None
        if actor is None:
            return await _reply(send, 401, "This AI connection is unknown or switched off.",
                                [(b"www-authenticate", b"Bearer")])
        if actor.agent_id is None:
            return await _reply(send, 403, "Use the token of an AI connection, not the owner token.")
        reset = CURRENT_TOKEN.set(token)
        try:
            await self.mcp_app(dict(scope, path="/", raw_path=b"/", root_path=""), receive, send)
        finally:
            CURRENT_TOKEN.reset(reset)
