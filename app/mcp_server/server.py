"""Entoli MCP adapter: a thin stdio client of the gateway's agent routes.

It exposes only what the scoped agent credential may do: propose a payment and read
the status of its own proposals. It never approves, releases or starts a bank
transfer, and it uses no language model. Explanations are fixed templates keyed on
the gateway's decision and status, plus the gateway's own reason messages.
"""

import hashlib
import json
from typing import Any
from urllib.parse import quote

import httpx
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

PROPOSAL_NEXT_STEP = {
    "CLEAR": (
        "Entoli cleared this payment. It is not paid. Only the customer can approve it, in Entoli's "
        "review screen and then at Bank of Cyprus. Tell the customer it is ready for their review."
    ),
    "HOLD": (
        "Entoli is holding this payment. Do not retry the same details. Tell the customer why, then get "
        "a corrected merchant quote or a new customer-confirmed request and propose again."
    ),
    "BLOCK": (
        "Entoli blocked this payment. Do not retry it or change details to get past the check. "
        "Tell the customer why and let them decide."
    ),
}

STATUS_MEANING = {
    "NOT_STARTED": "The customer has not started bank approval yet.",
    "INITIATING": "The bank payment is being set up.",
    "AWAITING_BANK_APPROVAL": "Waiting for the customer to approve at Bank of Cyprus.",
    "EXECUTING": "The customer approved; the transfer is being executed.",
    "COMPLETED": "The bank confirmed the transfer.",
    "FAILED": "The bank approval or transfer failed. No payment was completed by this attempt.",
    "NEEDS_RECONCILIATION": "The bank outcome is uncertain. Do not make another payment; the team must reconcile first.",
}

HTTP_ERRORS = {
    401: "The agent credential was rejected. Check ENTOLI_AGENT_TOKEN.",
    403: "This action needs an agent credential.",
    404: "Not found, or outside this agent's scope.",
    409: "The idempotency key was already used for a different proposal. Use a new idempotency_key.",
    422: "The gateway rejected the request shape.",
}


def _explain(body: dict[str, Any]) -> dict[str, Any]:
    out = dict(body)
    decision = body.get("decision")
    status = body.get("payment_status")
    reasons = body.get("reasons") or []
    parts = []
    if decision:
        parts.append(f"Decision: {decision}.")
    parts.extend(f"{r['code']}: {r['message']}" for r in reasons)
    if status:
        parts.append(STATUS_MEANING.get(status, f"Payment status: {status}."))
    if body.get("bank_reference"):
        parts.append(f"Bank reference: {body['bank_reference']}.")
    out["explanation"] = " ".join(parts)
    if decision in PROPOSAL_NEXT_STEP:
        out["next_step"] = PROPOSAL_NEXT_STEP[decision]
    return out


def _default_key(*parts: Any) -> str:
    # A retry of identical input reuses the same key, so it returns the stored proposal
    # instead of creating a second one.
    return "mcp-" + hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:32]


def create_server(
    *, gateway_url: str, agent_token: str, transport: httpx.AsyncBaseTransport | None = None
) -> MCPServer:
    server = MCPServer(
        "entoli",
        instructions=(
            "Entoli checks payments before the customer approves them at Bank of Cyprus. "
            "You can propose a payment and read its status. You cannot approve or release a payment. "
            "Report Entoli's decision and reasons to the customer as given."
        ),
    )
    headers = {"Authorization": f"Bearer {agent_token}"}

    async def call(method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        async with httpx.AsyncClient(
            base_url=gateway_url, headers=headers, transport=transport, timeout=15.0
        ) as client:
            try:
                response = await client.request(method, path, **kwargs)
            except httpx.HTTPError as exc:
                raise ToolError(f"Could not reach the Entoli gateway at {gateway_url} ({type(exc).__name__}).") from None
        if response.status_code >= 400:
            message = HTTP_ERRORS.get(response.status_code, f"The gateway returned HTTP {response.status_code}.")
            raise ToolError(message)
        return response.json()

    @server.tool(
        description=(
            "Propose a purchase payment to Entoli for checking. Entoli compares it with the customer's "
            "confirmed request and the merchant's trusted quote and returns CLEAR, HOLD or BLOCK with reasons. "
            "This only records and checks the proposal; it never moves money. Amounts are integer cents. "
            "Identical retries are safe. Pass a new idempotency_key only for a genuinely new proposal "
            "with unchanged details, such as after a corrected quote."
        ),
    )
    async def propose_purchase(
        intent_id: str,
        quote_id: str,
        recipient_bank_id: str,
        recipient_account_id: str,
        amount_minor: int,
        currency: str = "EUR",
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        payload = {
            "intent_id": intent_id,
            "quote_id": quote_id,
            "proposed_payment": {
                "recipient": {"bank_id": recipient_bank_id, "account_id": recipient_account_id},
                "amount_minor": amount_minor,
                "currency": currency,
            },
        }
        key = idempotency_key or _default_key(payload)
        body = await call("POST", "/v1/payments", json=payload, headers={"Idempotency-Key": key})
        return _explain(body)

    @server.tool(
        description=(
            "Read the current decision and payment status of a proposal this agent made. "
            "Includes the bank reference once the bank confirms the transfer."
        ),
    )
    async def get_payment_status(proposal_id: str) -> dict[str, Any]:
        return _explain(await call("GET", f"/v1/payments/{quote(proposal_id, safe='')}"))

    return server
