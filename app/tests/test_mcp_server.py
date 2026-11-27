import asyncio

import httpx
import pytest
from mcp import Client

from gateway.main import create_app
from mcp_server import create_server

AGENT_TOKEN = "agent-token-for-tests"
RECIPIENT = {"recipient_bank_id": "BCYPCY2N", "recipient_account_id": "sandbox-hotel-recipient"}


@pytest.fixture
def gateway(tmp_path):
    return create_app(
        db_path=tmp_path / "entoli.db",
        owner_token="owner-token-for-tests",
        agent_token=AGENT_TOKEN,
        demo_recipient_account_id="sandbox-hotel-recipient",
    )


def call(gateway, tool, arguments, token=AGENT_TOKEN):
    async def run():
        transport = httpx.ASGITransport(app=gateway)
        server = create_server(gateway_url="http://gateway", agent_token=token, transport=transport)
        async with Client(server) as client:
            return await client.call_tool(tool, arguments)

    return asyncio.run(run())


def propose(gateway, quote="quote_hotel_01", amount=18000, **extra):
    args = {"intent_id": "intent_hotel_01", "quote_id": quote, "amount_minor": amount, **RECIPIENT, **extra}
    return call(gateway, "propose_purchase", args)


def test_exposes_only_propose_and_status_tools(gateway):
    async def run():
        server = create_server(
            gateway_url="http://gateway", agent_token=AGENT_TOKEN, transport=httpx.ASGITransport(app=gateway)
        )
        async with Client(server) as client:
            return {tool.name for tool in (await client.list_tools()).tools}

    assert asyncio.run(run()) == {"propose_purchase", "get_payment_status"}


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
        {"intent_id": "intent_hotel_01", "quote_id": "quote_hotel_01", "amount_minor": 18000, **RECIPIENT},
        token="owner-token-for-tests",
    )

    assert result.is_error
