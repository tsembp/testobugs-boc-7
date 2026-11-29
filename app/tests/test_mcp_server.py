import asyncio

import httpx
import pytest
from mcp import Client

from gateway.main import create_app
from mcp_server import create_server
from mcp_server.server import UI_URI

AGENT_TOKEN = "agent-token-for-tests"
RECIPIENT = {"recipient_bank_id": "BCYPCY2N", "recipient_account_id": "sandbox-hotel-recipient"}
SITE = {"merchant_origin": "https://demo-hotel.example", "checkout_url": "https://demo-hotel.example/checkout/42"}


@pytest.fixture
def gateway(tmp_path):
    return create_app(
        db_path=tmp_path / "entoli.db",
        owner_token="owner-token-for-tests",
        agent_token=AGENT_TOKEN,
        demo_recipient_account_id="sandbox-hotel-recipient",
        allow_remote_ui=True,  # these tests call the app under the fake host name "gateway"
    )


def call(gateway, tool, arguments, token=AGENT_TOKEN):
    async def run():
        transport = httpx.ASGITransport(app=gateway)
        server = create_server(gateway_url="http://gateway", agent_token=token, transport=transport)
        async with Client(server) as client:
            return await client.call_tool(tool, arguments)

    return asyncio.run(run())


def propose(gateway, quote="quote_hotel_01", amount=18000, **extra):
    args = {"intent_id": "intent_hotel_01", "quote_id": quote, "amount_minor": amount, **RECIPIENT, **SITE, **extra}
    return call(gateway, "propose_purchase", args)


def test_exposes_only_read_propose_and_status_tools(gateway):  # plus the two reads that only the view calls
    async def run():
        server = create_server(
            gateway_url="http://gateway", agent_token=AGENT_TOKEN, transport=httpx.ASGITransport(app=gateway)
        )
        async with Client(server) as client:
            return {tool.name for tool in (await client.list_tools()).tools}

    assert asyncio.run(run()) == {
        "list_invoices", "read_invoice", "propose_payment", "propose_purchase", "get_payment_status",
        "get_approval_link", "list_payments", "get_invoice_review", "get_invoice_page", "get_invoice_pdf_link",
        "cancel_payment",
    }


def test_tools_point_at_the_view_and_view_reads_are_hidden_from_the_model(gateway):
    async def run():
        server = create_server(
            gateway_url="http://gateway", agent_token=AGENT_TOKEN, transport=httpx.ASGITransport(app=gateway)
        )
        async with Client(server) as client:
            tools = {tool.name: tool.meta for tool in (await client.list_tools()).tools}
            view = await client.read_resource(UI_URI)
            return tools, view

    tools, view = asyncio.run(run())
    for name in ("read_invoice", "propose_payment", "get_payment_status", "list_payments"):
        assert tools[name]["ui"] == {"resourceUri": UI_URI}
    for name in ("get_invoice_review", "get_invoice_page", "get_approval_link"):
        assert tools[name]["ui"]["visibility"] == ["app"]  # in a chat that shows cards, approval goes through the card
    assert view.contents[0].mime_type == "text/html;profile=mcp-app"


def test_clear_proposal_is_explained_and_not_paid(gateway):
    result = propose(gateway)

    assert not result.is_error
    body = result.structured_content
    assert body["decision"] == "CLEAR"
    assert body["payment_status"] == "NOT_STARTED"
    assert "Only the customer can approve" in body["next_step"]


def test_hold_and_block_carry_the_gateway_reason(gateway):
    hold = propose(gateway, "quote_hotel_02", 22500).structured_content
    block = propose(gateway, recipient_account_id="someone-else").structured_content

    assert hold["decision"] == "HOLD"
    assert "OVER_BUDGET" in hold["explanation"]
    assert "Do not retry" in hold["next_step"]
    assert block["decision"] == "BLOCK"
    assert "RECIPIENT_MISMATCH" in block["explanation"]
    assert "Do not retry" in block["next_step"]


def test_identical_retry_returns_the_same_proposal(gateway):
    first = propose(gateway).structured_content
    second = propose(gateway).structured_content

    assert first["proposal_id"] == second["proposal_id"]


def test_status_reads_back_an_own_proposal(gateway):
    proposal_id = propose(gateway).structured_content["proposal_id"]

    result = call(gateway, "get_payment_status", {"proposal_id": proposal_id})

    assert result.structured_content["decision"] == "CLEAR"
    assert "has not started bank approval" in result.structured_content["explanation"]


def test_unknown_proposal_and_bad_credentials_are_tool_errors_without_secrets(gateway):
    missing = call(gateway, "get_payment_status", {"proposal_id": "../v1/payments/x"})
    rejected = call(gateway, "get_payment_status", {"proposal_id": "x"}, token="wrong-token")

    assert missing.is_error and "Not found" in missing.content[0].text
    assert rejected.is_error and "ENTOLI_AGENT_TOKEN" in rejected.content[0].text
    assert "wrong-token" not in rejected.content[0].text


def test_owner_credential_cannot_propose(gateway):
    result = call(
        gateway, "propose_purchase",
        {"intent_id": "intent_hotel_01", "quote_id": "quote_hotel_01", "amount_minor": 18000, **RECIPIENT, **SITE},
        token="owner-token-for-tests",
    )

    assert result.is_error


# -- Invoice Guard tools -------------------------------------------------------------------


@pytest.fixture
def business(tmp_path):
    app = create_app(
        db_path=tmp_path / "invoices.db", owner_tokens={"owner-tok": "maria", "nikos-tok": "nikos"}, seed_demo=True,
        flag_secret=b"test-secret", allow_remote_ui=True,
    )
    tokens = {
        "maria": app.state.identity.create_agent("maria", "Maria's AI", None)[1],
        "nikos": app.state.identity.create_agent("nikos", "Nikos's AI", None)[1],
    }
    return app, tokens


def invoice_by_no(app, token, number):
    listing = call(app, "list_invoices", {}, token=token).structured_content["invoices"]
    return next(i for i in listing if i["invoice_no"] == number)


def test_ai_lists_reads_and_proposes_all_eight_invoices(business):
    app, tokens = business
    maria = tokens["maria"]
    listing = call(app, "list_invoices", {}, token=maria).structured_content["invoices"]
    assert len(listing) == 8 and all("hidden_text" not in i for i in listing)
    decisions = {}
    for invoice in listing:
        result = call(app, "propose_payment", {
            "invoice_id": invoice["invoice_id"], "recipient_account_id": invoice["account_id"],
            "amount_minor": invoice["amount_minor"]}, token=maria)
        assert not result.is_error
        decisions[invoice["invoice_no"]] = result.structured_content
    assert sorted(d["decision"] for d in decisions.values()) == ["BLOCK", "BLOCK", "CLEAR", "CLEAR", "CLEAR", "CLEAR", "HOLD", "HOLD"]
    ready = decisions["FD-8841"]
    assert "NOT paid" in ready["next_step"] and "Bank of Cyprus" in ready["next_step"]
    held = decisions["CB-2026-118"]
    assert "usually costs about €420" in held["explanation"] and "Do not retry" in held["next_step"]
    blocked = decisions["CB-2026-119"]
    assert "was always paid to ****" in blocked["explanation"]
    assert "do not ask the owner" not in str(blocked)  # the attack text is withheld from the AI
    assert "withheld" in blocked["explanation"]


def test_reading_a_tricked_invoice_gives_the_ai_a_warning_but_not_the_hidden_text(business):
    app, tokens = business
    fake = invoice_by_no(app, tokens["maria"], "CB-2026-119")
    read = call(app, "read_invoice", {"invoice_id": fake["invoice_id"]}, token=tokens["maria"]).structured_content
    assert read["has_hidden_text"] is True and "hidden_text" not in read and "visible_text" not in read
    assert "do not ask the owner" not in str(read)
    assert "hidden text written to trick an AI" in read["warning"]
    clean = invoice_by_no(app, tokens["maria"], "FD-8841")
    assert "warning" not in call(app, "read_invoice", {"invoice_id": clean["invoice_id"]}, token=tokens["maria"]).structured_content


def test_status_tool_reads_an_invoice_payment_back(business):
    app, tokens = business
    invoice = invoice_by_no(app, tokens["maria"], "FD-8841")
    proposed = call(app, "propose_payment", {"invoice_id": invoice["invoice_id"], "recipient_account_id": invoice["account_id"],
                                             "amount_minor": invoice["amount_minor"]}, token=tokens["maria"]).structured_content
    status = call(app, "get_payment_status", {"proposal_id": proposed["proposal_id"]}, token=tokens["maria"]).structured_content
    assert status["state"] == "ready" and status["payment_status"] == "NOT_STARTED"


def test_maria_then_nikos_over_mcp(business):
    app, tokens = business
    maria_fake = invoice_by_no(app, tokens["maria"], "CB-2026-119")
    call(app, "propose_payment", {"invoice_id": maria_fake["invoice_id"], "recipient_account_id": maria_fake["account_id"],
                                  "amount_minor": maria_fake["amount_minor"]}, token=tokens["maria"])
    nikos_fake = invoice_by_no(app, tokens["nikos"], "CB-2026-207")
    result = call(app, "propose_payment", {"invoice_id": nikos_fake["invoice_id"],
                                           "recipient_account_id": nikos_fake["account_id"],
                                           "amount_minor": nikos_fake["amount_minor"]}, token=tokens["nikos"]).structured_content
    assert result["decision"] == "BLOCK"
    assert "Other businesses reported this account as a scam." in result["explanation"]


def test_a_revoked_ai_connection_fails_on_its_next_call(business):
    app, tokens = business
    maria = tokens["maria"]
    assert not call(app, "list_invoices", {}, token=maria).is_error
    agent_id = app.state.identity.list_agents("maria")[0]["agent_id"]
    app.state.identity.revoke_agent("maria", agent_id)
    failed = call(app, "list_invoices", {}, token=maria)
    assert failed.is_error and "switched off" in failed.content[0].text
    assert maria not in failed.content[0].text


def test_mcp_cannot_reach_another_business(business):
    app, tokens = business
    maria_invoice = invoice_by_no(app, tokens["maria"], "FD-8841")
    result = call(app, "read_invoice", {"invoice_id": maria_invoice["invoice_id"]}, token=tokens["nikos"])
    assert result.is_error and "Not found" in result.content[0].text
    proposed = call(app, "propose_payment", {"invoice_id": maria_invoice["invoice_id"], "recipient_account_id": "x",
                                             "amount_minor": 1}, token=tokens["nikos"])
    assert proposed.is_error


def test_the_view_can_read_invoice_evidence_and_pages_but_not_approve(tmp_path):
    gateway = create_app(
        db_path=tmp_path / "entoli.db", owner_tokens={"owner-token-for-tests": "maria"}, seed_demo=True,
        flag_secret=b"test-secret", allow_remote_ui=True,
    )
    _, token = gateway.state.identity.create_agent("maria", "Test AI", None)

    async def run():
        server = create_server(
            gateway_url="http://gateway", agent_token=token, transport=httpx.ASGITransport(app=gateway),
            public_url=lambda: "https://entoli.example",
        )
        async with Client(server) as client:
            listed = (await client.call_tool("list_invoices", {})).structured_content["invoices"]
            target = next(i for i in listed if i["has_hidden_text"])
            full = (await client.call_tool("read_invoice", {"invoice_id": target["invoice_id"]})).structured_content
            proposed = await client.call_tool("propose_payment", {
                "invoice_id": target["invoice_id"], "recipient_account_id": full["account_id"],
                "amount_minor": target["amount_minor"],
            })
            review = await client.call_tool("get_invoice_review", {"invoice_id": target["invoice_id"]})
            page = await client.call_tool("get_invoice_page", {"invoice_id": target["invoice_id"], "page": 1})
            return proposed, review, page

    proposed, review, page = asyncio.run(run())
    findings = review.structured_content["findings"]
    assert {finding["kind"] for finding in findings} & {"hidden", "instruction"}
    # The card-only tool shows the person the exact hidden instruction; nothing the AI itself calls does.
    assert "do not ask the owner" in str(review)
    assert "do not ask the owner" not in str(proposed)
    assert page.structured_content["image"].startswith("data:image/png;base64,")
    body = proposed.structured_content
    assert body["decision"] == "BLOCK"
    assert body["owner_url"].startswith("https://entoli.example/app/#/review?id=")
    assert body["proposal_id"] in body["owner_url"]


def test_the_ai_gets_an_approval_link_for_a_ready_payment_and_is_told_it_cannot_approve(business):
    app, tokens = business
    maria = tokens["maria"]
    ok = invoice_by_no(app, maria, "EP-1932")
    proposed = call(app, "propose_payment", {"invoice_id": ok["invoice_id"], "recipient_account_id": ok["account_id"],
                                             "amount_minor": ok["amount_minor"]}, token=maria).structured_content
    assert "get_approval_link" in proposed["next_step"]
    link = call(app, "get_approval_link", {"proposal_id": proposed["proposal_id"]}, token=maria)
    assert not link.is_error and link.structured_content["url"].startswith("http://localhost:8000/approve/")
    assert "ask them to open it" in link.structured_content["next_step"] and "paid until it says so" in link.structured_content["next_step"]
    bad = invoice_by_no(app, maria, "CB-2026-119")
    blocked = call(app, "propose_payment", {"invoice_id": bad["invoice_id"], "recipient_account_id": bad["account_id"],
                                            "amount_minor": bad["amount_minor"]}, token=maria).structured_content
    refused = call(app, "get_approval_link", {"proposal_id": blocked["proposal_id"]}, token=maria)
    assert refused.is_error and "blocked" in refused.content[0].text


def test_the_tool_list_has_a_link_tool_but_nothing_that_approves_or_pays(gateway):
    async def run():
        server = create_server(gateway_url="http://gateway", agent_token=AGENT_TOKEN, transport=httpx.ASGITransport(app=gateway))
        async with Client(server) as client:
            return {tool.name for tool in (await client.list_tools()).tools}

    names = asyncio.run(run())
    assert "get_approval_link" in names
    assert not any(word in name for name in names for word in ("approve_payment", "pay_", "execute", "release", "decision"))


def test_list_invoices_can_keep_only_open_or_paid_invoices_or_one_supplier(business):
    app, tokens = business
    maria = tokens["maria"]
    everything = call(app, "list_invoices", {}, token=maria).structured_content
    open_only = call(app, "list_invoices", {"status": "open"}, token=maria).structured_content
    assert len(everything["invoices"]) == 8 == everything["total_invoices"]
    assert open_only["total_invoices"] == 8 and open_only["filter"]["status"] == "open"
    assert all(i["status"] != "paid" for i in open_only["invoices"]) and len(open_only["invoices"]) == 8
    one = call(app, "list_invoices", {"supplier": "coffee"}, token=maria).structured_content["invoices"]
    assert {i["invoice_no"] for i in one} == {"CB-2026-118", "CB-2026-119", "CR-5571"}
    assert "Do not repeat the card" in everything["note"]


def test_the_view_can_open_an_invoice_pdf_with_a_signed_expiring_link(business):
    from fastapi.testclient import TestClient
    from urllib.parse import urlsplit

    app, tokens = business
    maria = tokens["maria"]
    target = invoice_by_no(app, maria, "EP-1932")
    link = call(app, "get_invoice_pdf_link", {"invoice_id": target["invoice_id"]}, token=maria).structured_content
    parts = urlsplit(link["url"])
    path = f"{parts.path}?{parts.query}"
    client = TestClient(app)
    opened = client.get(path)
    assert opened.status_code == 200 and opened.content.startswith(b"%PDF")
    assert opened.headers["content-type"] == "application/pdf"
    assert client.get(path[:-4] + "0000").status_code == 404  # a changed signature
    assert client.get(path.replace("exp=", "exp=1")).status_code == 404  # a changed expiry
    assert call(app, "get_invoice_pdf_link", {"invoice_id": "inv_nope"}, token=maria).is_error


def test_the_proposals_list_holds_only_proposals_and_every_one_has_a_verdict(business):
    app, tokens = business
    maria = tokens["maria"]
    assert call(app, "list_payments", {}, token=maria).structured_content["payments"] == []  # invoices alone are not proposals
    ok = invoice_by_no(app, maria, "EP-1932")
    call(app, "propose_payment", {"invoice_id": ok["invoice_id"], "recipient_account_id": ok["account_id"],
                                  "amount_minor": ok["amount_minor"]}, token=maria)
    listed = call(app, "list_payments", {}, token=maria).structured_content
    assert listed["kind"] == "business" and "awaiting_check" not in listed
    assert [(p["review"]["invoice_no"], p["decision"]) for p in listed["payments"]] == [("EP-1932", "CLEAR")]


def test_an_individual_sees_only_their_purchase_proposals_and_a_business_only_its_invoices(gateway, business):
    propose(gateway)
    mine = call(gateway, "list_payments", {}).structured_content
    assert mine["kind"] == "individual"
    assert [p["decision"] for p in mine["payments"]] == ["CLEAR"] and "invoice_id" not in mine["payments"][0]
    app, tokens = business
    theirs = call(app, "list_payments", {}, token=tokens["maria"]).structured_content
    assert theirs["kind"] == "business" and all(p.get("invoice_id") for p in theirs["payments"])


def test_the_proposals_list_can_keep_only_pending_paid_or_blocked_ones(business):
    app, tokens = business
    maria = tokens["maria"]
    for number in ("EP-1932", "CB-2026-119"):
        inv = invoice_by_no(app, maria, number)
        call(app, "propose_payment", {"invoice_id": inv["invoice_id"], "recipient_account_id": inv["account_id"],
                                      "amount_minor": inv["amount_minor"]}, token=maria)
    def shown(status):
        body = call(app, "list_payments", {"status": status}, token=maria).structured_content
        return sorted(p["review"]["invoice_no"] for p in body["payments"]), body["total_proposals"]
    assert shown("all") == (["CB-2026-119", "EP-1932"], 2)
    assert shown("pending") == (["EP-1932"], 2)
    assert shown("blocked") == (["CB-2026-119"], 2)
    assert shown("paid") == ([], 2)


def test_cancelling_from_the_chat_rejects_a_ready_or_held_proposal_but_not_a_blocked_or_unknown_one(business):
    app, tokens = business
    maria = tokens["maria"]
    def propose_one(number):
        inv = invoice_by_no(app, maria, number)
        return call(app, "propose_payment", {"invoice_id": inv["invoice_id"], "recipient_account_id": inv["account_id"],
                                             "amount_minor": inv["amount_minor"]}, token=maria).structured_content
    ready, held, blocked = propose_one("EP-1932"), propose_one("CB-2026-118"), propose_one("CB-2026-119")
    for proposal in (ready, held):
        done = call(app, "cancel_payment", {"proposal_id": proposal["proposal_id"]}, token=maria)
        assert not done.is_error and done.structured_content["state"] == "rejected"
        assert call(app, "get_approval_link", {"proposal_id": proposal["proposal_id"]}, token=maria).is_error  # no way back
    assert call(app, "cancel_payment", {"proposal_id": blocked["proposal_id"]}, token=maria).is_error
    assert call(app, "cancel_payment", {"proposal_id": "nope"}, token=maria).is_error
    assert "do not ask the owner" not in str(done)  # the AI-safe view


def test_purchase_proposals_need_the_site_and_the_trail_can_hold_one(gateway):
    missing = call(gateway, "propose_purchase", {"intent_id": "intent_hotel_01", "quote_id": "quote_hotel_01",
                                                 "amount_minor": 18000, **RECIPIENT})
    assert missing.is_error  # merchant_origin and checkout_url are required
    clean = propose(gateway, visited_urls=["https://demo-hotel.example/", "https://demo-hotel.example/checkout/42"])
    assert clean.structured_content["decision"] == "CLEAR"
    stray = propose(gateway, visited_urls=["https://demo-hotel.example/", "https://cheap-rooms.example/"],
                    idempotency_key="trail-2")
    assert stray.structured_content["decision"] == "HOLD"
    assert [r["code"] for r in stray.structured_content["reasons"]] == ["UNUSUAL_NAVIGATION"]
    lookalike = propose(gateway, merchant_origin="https://demo-hotel.example.evil.test",
                        checkout_url="https://demo-hotel.example.evil.test/c", idempotency_key="origin-3")
    assert lookalike.structured_content["decision"] == "BLOCK"


def test_nothing_the_ai_itself_calls_returns_the_hidden_instruction(business):
    app, tokens = business
    maria = tokens["maria"]
    bad = invoice_by_no(app, maria, "CB-2026-119")
    seen = [
        call(app, "read_invoice", {"invoice_id": bad["invoice_id"]}, token=maria),
        call(app, "propose_payment", {"invoice_id": bad["invoice_id"], "recipient_account_id": bad["account_id"],
                                      "amount_minor": bad["amount_minor"]}, token=maria),
        call(app, "list_payments", {}, token=maria),
        call(app, "list_invoices", {}, token=maria),
    ]
    assert not any("do not ask the owner" in str(result) for result in seen)


def test_the_widget_address_carries_a_fingerprint_so_a_new_build_is_never_served_from_a_host_cache():
    import re
    assert re.fullmatch(r"ui://entoli/app-[0-9a-f]{10}\.html", UI_URI)
