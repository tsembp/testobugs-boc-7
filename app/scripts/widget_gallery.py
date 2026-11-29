"""Local preview of every Entoli chat widget state, in a test host that speaks the MCP Apps protocol.

Run from app/:  .venv/bin/python scripts/widget_gallery.py   then open http://localhost:8100
It starts its own gateway (port 8010, temporary database, synthetic data), so it never touches the live app.
After changing the widget: `npm run build` in app/mcp_widget, then reload the page.
"""

import asyncio
import json
import os
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import uvicorn
from mcp import Client

APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP))
from gateway.main import create_app  # noqa: E402

GATEWAY_PORT, HOST_PORT = 8010, 8100
WIDGET = APP / "mcp_server" / "ui" / "entoli-app.html"
PAGE = Path(__file__).with_name("widget_gallery.html")

os.environ.setdefault("ENTOLI_OWNER_URL", f"http://localhost:{GATEWAY_PORT}")  # so Open PDF works here
app = create_app(db_path=Path(tempfile.mkdtemp()) / "gallery.sqlite3", owner_tokens={"tok-maria": "maria"},
                 seed_demo=True, flag_secret=b"gallery", public_url=f"http://localhost:{GATEWAY_PORT}")
_, TOKEN = app.state.identity.create_agent("maria", "Gallery AI", None)
server = uvicorn.Server(uvicorn.Config(app, port=GATEWAY_PORT, log_level="warning"))
threading.Thread(target=server.run, daemon=True).start()
while not server.started:
    time.sleep(0.05)


async def call(name: str, arguments: dict | None = None) -> dict:
    async with Client(f"http://localhost:{GATEWAY_PORT}/mcp/t/{TOKEN}") as client:
        result = await client.call_tool(name, arguments or {})
    return result.model_dump(by_alias=True, exclude_none=True, mode="json")


# Give the payments list something to show.
for invoice, account, amount in (("inv_demo_maria_bakehouse", "SANDBOX-SUPPLIER-4587", 46000),
                                 ("inv_demo_maria_coffee_trick", "SANDBOX-SUPPLIER-4521", 500000),
                                 ("inv_demo_maria_dairy", "SANDBOX-SUPPLIER-4532", 31050),
                                 ("inv_demo_maria_packaging_ready", "SANDBOX-SUPPLIER-4543", 18640)):
    asyncio.run(call("propose_payment", {"invoice_id": invoice, "recipient_account_id": account, "amount_minor": amount}))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, body: str, kind: str) -> None:
        self.send_response(200)
        self.send_header("content-type", kind)
        self.send_header("cache-control", "no-store")
        self.end_headers()
        self.wfile.write(body.encode())

    def do_GET(self):
        if self.path.startswith("/widget.html"):
            self.send(WIDGET.read_text(encoding="utf-8"), "text/html")
        else:
            self.send(PAGE.read_text(encoding="utf-8"), "text/html")

    def do_POST(self):
        params = json.loads(self.rfile.read(int(self.headers["content-length"])))
        self.send(json.dumps(asyncio.run(call(params["name"], params.get("arguments")))), "application/json")


print(f"Widget gallery: http://localhost:{HOST_PORT}   (Ctrl+C to stop)")
ThreadingHTTPServer(("127.0.0.1", HOST_PORT), Handler).serve_forever()
