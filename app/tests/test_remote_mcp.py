"""The AI connector over real HTTP: a live server, the real MCP client, and tokens in the URL or a header."""

import asyncio
import socket
import threading
import time
from types import SimpleNamespace

import httpx
import pytest
import uvicorn
from mcp import Client

from gateway.main import create_app

TOKENS = {"tok-maria": "maria", "tok-nikos": "nikos"}
ACCEPT = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}


@pytest.fixture
def live(tmp_path):
    app = create_app(db_path=tmp_path / "r.sqlite3", owner_tokens=TOKENS, seed_demo=True, flag_secret=b"test-secret")
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning", lifespan="on"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    assert server.started
    base = f"http://127.0.0.1:{sock.getsockname()[1]}"
    yield SimpleNamespace(app=app, base=base, identity=app.state.identity)
    server.should_exit = True
    thread.join(5)


def connect(url, tool, arguments=None):
    async def run():
        async with Client(url) as client:
            return await client.call_tool(tool, arguments or {})

    return asyncio.run(run())


def rpc(base, method, params=None, headers=None, path="/mcp"):
    return httpx.post(base + path, headers={**ACCEPT, **(headers or {})},
                      json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})


def new_token(live, owner="maria"):
    agent, token = live.identity.create_agent(owner, "Test AI", None)
    return agent["agent_id"], token


def test_real_mcp_client_connects_with_the_token_in_the_url_and_proposes_payments(live):
    _, token = new_token(live)
    url = f"{live.base}/mcp/t/{token}"
    async def run():
        async with Client(url) as client:
            tools = {t.name for t in (await client.list_tools()).tools}
            invoices = (await client.call_tool("list_invoices", {})).structured_content["invoices"]
            fake = next(i for i in invoices if i["invoice_no"] == "CB-2026-119")
            read = (await client.call_tool("read_invoice", {"invoice_id": fake["invoice_id"]})).structured_content
            ok = next(i for i in invoices if i["invoice_no"] == "EP-1932")
            proposed = (await client.call_tool("propose_payment", {
                "invoice_id": ok["invoice_id"], "recipient_account_id": ok["account_id"],
                "amount_minor": ok["amount_minor"]})).structured_content
            return tools, len(invoices), read, proposed
    tools, count, read, proposed = asyncio.run(run())
    assert {"list_invoices", "read_invoice", "propose_payment", "get_payment_status"} <= tools
    assert count == 8 and read["has_hidden_text"] is True and "do not ask the owner" not in str(read)
    assert proposed["decision"] == "CLEAR" and "NOT paid" in proposed["next_step"]


def test_header_form_works_for_clients_that_can_send_headers(live):
    _, token = new_token(live)
    response = rpc(live.base, "tools/list", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert "propose_payment" in response.text


def test_each_request_runs_as_its_own_agent_with_no_mixing(live):
    _, maria = new_token(live, "maria")
    _, nikos = new_token(live, "nikos")
    seen = {}
    def ask(name, token):
        result = connect(f"{live.base}/mcp/t/{token}", "list_invoices")
        seen[name] = sorted(i["invoice_no"] for i in result.structured_content["invoices"])
    threads = [threading.Thread(target=ask, args=(n, t)) for n, t in (("maria", maria), ("nikos", nikos)) * 3]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert "FD-8841" in seen["maria"] and "CB-2026-207" not in seen["maria"]
    assert "CB-2026-207" in seen["nikos"] and "FD-8841" not in seen["nikos"]


def test_unknown_owner_and_switched_off_tokens_are_refused_at_once(live):
    agent_id, token = new_token(live)
    assert rpc(live.base, "tools/list", path=f"/mcp/t/{token}").status_code == 200
    assert rpc(live.base, "tools/list", path="/mcp/t/eag_doesnotexist12345").status_code == 401
    assert rpc(live.base, "tools/list").status_code == 401
    assert rpc(live.base, "tools/list", headers={"Authorization": "Bearer tok-maria"}).status_code == 403  # owner token
    live.identity.revoke_agent("maria", agent_id)
    refused = rpc(live.base, "tools/list", path=f"/mcp/t/{token}")
    assert refused.status_code == 401 and token not in refused.text
    assert rpc(live.base, "tools/list", path="/mcp/elsewhere").status_code == 404


def test_off_localhost_only_the_connector_and_health_are_reachable(live):
    _, token = new_token(live)
    tunnel = {"Host": "abc-def.trycloudflare.com"}
    assert httpx.get(live.base + "/health", headers=tunnel).status_code == 200
    for path in ("/app/", "/", "/v1/invoices", "/v1/me", "/v1/demo/businesses", "/docs", "/v1/bank/callback"):
        assert httpx.get(live.base + path, headers=tunnel).status_code == 404, path
    assert httpx.post(live.base + "/v1/payments/x/start-approval", headers=tunnel).status_code == 404
    assert rpc(live.base, "tools/list", headers=tunnel, path=f"/mcp/t/{token}").status_code == 200
    assert httpx.get(live.base + "/app/").status_code == 200  # localhost still serves the owner screens


def test_remote_ui_can_be_allowed_for_a_real_deployment(tmp_path):
    app = create_app(db_path=tmp_path / "d.sqlite3", owner_tokens=TOKENS, allow_remote_ui=True)
    from fastapi.testclient import TestClient
    client = TestClient(app, base_url="https://entoli.example.org")
    assert client.get("/app/").status_code == 200
    assert client.get("/v1/me", headers={"Authorization": "Bearer tok-maria"}).status_code == 200


def test_connector_cannot_pay_it_can_only_propose(live):
    _, token = new_token(live)
    tools = {t["name"] for t in rpc(live.base, "tools/list", path=f"/mcp/t/{token}").json()["result"]["tools"]}
    assert not any(word in name for name in tools for word in ("approve", "pay_", "execute", "release", "decision"))


FIXED = "eag_" + "k" * 43  # test-only token


def test_a_fixed_connector_token_survives_a_restart_and_can_be_switched_off(tmp_path, monkeypatch):
    import json
    monkeypatch.setenv("ENTOLI_PROVISIONED_AGENTS", json.dumps({FIXED: "maria"}))
    db = tmp_path / "p.sqlite3"
    first = create_app(db_path=db, owner_tokens=TOKENS, seed_demo=True, flag_secret=b"s")
    assert first.state.identity.resolve(FIXED).owner_id == "maria"
    restarted = create_app(db_path=db, owner_tokens=TOKENS, seed_demo=True, flag_secret=b"s")  # same token, same DB
    agent = restarted.state.identity.resolve(FIXED)
    assert agent.agent_id is not None and len(restarted.state.identity.list_agents("maria")) == 1  # not duplicated
    restarted.state.identity.revoke_agent("maria", agent.agent_id)
    again = create_app(db_path=db, owner_tokens=TOKENS, seed_demo=True, flag_secret=b"s")
    assert again.state.identity.resolve(FIXED) is None  # off stays off while the database lives
    wiped = create_app(db_path=tmp_path / "new.sqlite3", owner_tokens=TOKENS, seed_demo=True, flag_secret=b"s")
    assert wiped.state.identity.resolve(FIXED) is not None  # a wiped disk re-provisions it from the settings


@pytest.mark.parametrize("value", ['not json', '["a"]', '{"eag_short": "maria"}', json_ := '{"%s": "nobody"}' % FIXED])
def test_bad_provisioned_agent_settings_stop_the_app_from_starting(tmp_path, monkeypatch, value):
    monkeypatch.setenv("ENTOLI_PROVISIONED_AGENTS", value)
    with pytest.raises(ValueError):
        create_app(db_path=tmp_path / "b.sqlite3", owner_tokens=TOKENS)
