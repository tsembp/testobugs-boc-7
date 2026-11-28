from types import SimpleNamespace
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx
import pytest

from gateway.boc.client import BocError
from gateway.main import create_app

OWNER = {"Authorization": "Bearer owner-test-token"}
AGENT = {"Authorization": "Bearer agent-test-token"}
HOTEL_ACCOUNT = "synthetic-hotel-account"
pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


class TestBank:
    __test__ = False

    def __init__(self):
        self.started = []
        self.executed = []
        self.start_error = None
        self.execute_error = None

    def approval_url(self, *, payment_id, state):
        return "https://sandbox-apis.bankofcyprus.com/authorize?" + urlencode(
            {"paymentid": payment_id, "state": state}
        )

    def start_payment(self, **payment):
        self.started.append(payment)
        if self.start_error:
            raise self.start_error
        payment_id = "sandbox-payment-id"
        return SimpleNamespace(
            payment_id=payment_id,
            approval_url=self.approval_url(payment_id=payment_id, state=payment["state"]),
        )

    def complete_payment(self, **payment):
        self.executed.append(payment)
        if self.execute_error:
            raise self.execute_error
        return SimpleNamespace(code="CPLT", bank_reference="sandbox-bank-reference")


@pytest.fixture
async def checkout(tmp_path):
    bank = TestBank()
    app = create_app(
        db_path=tmp_path / "test.sqlite3",
        owner_token="owner-test-token",
        agent_token="agent-test-token",
        boc_client=bank,
        demo_recipient_account_id=HOTEL_ACCOUNT,
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://localhost:8000",
    ) as client:
        yield client, bank


async def propose(client, *, key="checkout-01", quote="quote_hotel_01",
            amount=18000, account=HOTEL_ACCOUNT):
    response = await client.post(
        "/v1/payments",
        headers={**AGENT, "Idempotency-Key": key},
        json={
            "intent_id": "intent_hotel_01",
            "quote_id": quote,
            "merchant_origin": "https://demo-hotel.example",
            "checkout_url": "https://demo-hotel.example/checkout/42",
            "proposed_payment": {
                "recipient": {"bank_id": "BCYPCY2N", "account_id": account},
                "amount_minor": amount,
                "currency": "EUR",
            },
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


async def start(client, proposal_id, headers=OWNER):
    return await client.post(f"/v1/payments/{proposal_id}/start-approval", headers=headers)


def state_from(response):
    return parse_qs(urlsplit(response.json()["approval_url"]).query)["state"][0]


async def callback(client, state):
    return await client.get(
        "/v1/bank/callback",
        params={"state": state, "code": "sandbox-test-authorization"},
        follow_redirects=False,
    )


async def test_owner_starts_and_browser_completes_the_saved_payment_once(checkout):
    client, bank = checkout
    proposal = await propose(client)
    proposal_id = proposal["proposal_id"]
    assert proposal["decision"] == "CLEAR"
    assert (await start(client, proposal_id, AGENT)).status_code == 403
    assert bank.started == []

    approval = await start(client, proposal_id)
    assert approval.status_code == 200
    assert approval.json()["payment_status"] == "AWAITING_BANK_APPROVAL"
    assert (await start(client, proposal_id)).json() == approval.json()
    assert len(bank.started) == 1
    assert bank.started[0]["account_id"] == HOTEL_ACCOUNT
    assert bank.started[0]["amount_minor"] == 18000

    state = state_from(approval)
    result = await callback(client, state)
    assert result.status_code == 303
    assert result.headers["referrer-policy"] == "no-referrer"
    assert result.headers["cache-control"] == "no-store"
    assert urlsplit(result.headers["location"]).query == ""
    assert (await client.get(result.headers["location"])).json()["payment_status"] == "COMPLETED"
    assert (await callback(client, state)).status_code == 303
    assert bank.executed == [
        {"payment_id": "sandbox-payment-id", "code": "sandbox-test-authorization"}
    ]

    summary = (await client.get(f"/v1/payments/{proposal_id}", headers=AGENT)).json()
    assert summary["payment_status"] == "COMPLETED"
    assert summary["bank_reference"] == "sandbox-bank-reference"
    assert (await propose(client, key="second-payment"))["decision"] == "BLOCK"


async def test_holds_and_blocks_do_not_reach_bank(checkout):
    client, bank = checkout
    held = await propose(client, key="price", quote="quote_hotel_02", amount=22500)
    blocked = await propose(client, key="recipient", account="other-synthetic-account")
    assert held["decision"] == "HOLD"
    assert blocked["decision"] == "BLOCK"
    assert (await start(client, held["proposal_id"])).status_code == 409
    assert (await start(client, blocked["proposal_id"])).status_code == 409
    assert bank.started == []


async def test_callback_state_and_original_browser_session_are_required(checkout):
    client, bank = checkout
    approval = await start(client, (await propose(client))["proposal_id"])
    state = state_from(approval)
    assert (await callback(client, "unrelated-state")).status_code == 400
    cookies = list(client.cookies.jar)
    client.cookies.clear()
    assert (await callback(client, state)).status_code == 400
    assert bank.executed == []
    for cookie in cookies:
        client.cookies.jar.set_cookie(cookie)
    assert (await callback(client, state)).status_code == 303
    assert len(bank.executed) == 1


async def test_two_clear_proposals_cannot_start_the_same_purchase(checkout):
    client, bank = checkout
    first = await propose(client, key="first")
    second = await propose(client, key="second")
    assert first["decision"] == second["decision"] == "CLEAR"
    assert (await start(client, first["proposal_id"])).status_code == 200
    assert (await start(client, second["proposal_id"])).status_code == 409
    assert len(bank.started) == 1


async def test_uncertain_initiation_stays_reserved(checkout):
    client, bank = checkout
    proposal = await propose(client)
    bank.start_error = BocError("synthetic timeout", uncertain=True)
    assert (await start(client, proposal["proposal_id"])).status_code == 502
    assert (await start(client, proposal["proposal_id"])).status_code == 409
    assert (await client.get(
        f"/v1/payments/{proposal['proposal_id']}", headers=OWNER
    )).json()["payment_status"] == "NEEDS_RECONCILIATION"
    assert len(bank.started) == 1


async def test_uncertain_execution_is_never_reissued_on_callback_replay(checkout):
    client, bank = checkout
    proposal = await propose(client)
    bank.execute_error = BocError("synthetic timeout", uncertain=True)
    state = state_from(await start(client, proposal["proposal_id"]))
    assert (await callback(client, state)).status_code == 303
    assert (await callback(client, state)).status_code == 303
    assert (await client.get(
        f"/v1/payments/{proposal['proposal_id']}", headers=OWNER
    )).json()["payment_status"] == "NEEDS_RECONCILIATION"
    assert len(bank.executed) == 1


async def test_checkout_through_the_bank_adapter_with_mocked_http(tmp_path):
    import json

    from gateway.boc.client import BocClient

    calls = []

    def bank_response(request):
        path = request.url.path
        calls.append(path)
        if path.endswith("/oauth2/token"):
            form = parse_qs(request.content.decode())
            if form["grant_type"] == ["client_credentials"]:
                return httpx.Response(200, json={"access_token": "synthetic-app-token"})
            assert form["code"] == ["sandbox-test-authorization"]
            return httpx.Response(200, json={"access_token": "synthetic-user-token"})
        if path.endswith("/jwssignverifyapi/sign"):
            assert request.headers["tppId"] == "singpaymentdata"
            payment = json.loads(request.content)
            assert payment["creditor"]["accountId"] == HOTEL_ACCOUNT
            assert payment["transactionAmount"] == {"amount": 180, "currency": "EUR"}
            return httpx.Response(200, json={"payload": "signed", "signatures": [{"signature": "demo"}]})
        if path.endswith("/v1/payments/initiate"):
            assert request.headers["Authorization"] == "Bearer synthetic-app-token"
            return httpx.Response(
                201, json={"authCodeNeeded": True, "payment": {"paymentId": "sandbox-payment-id"}},
            )
        assert path.endswith("/v1/payments/sandbox-payment-id/execute")
        assert request.headers["Authorization"] == "Bearer synthetic-user-token"
        return httpx.Response(200, json={"code": "CPLT", "refNumber": "sandbox-ref"})

    with httpx.Client(transport=httpx.MockTransport(bank_response)) as bank_http:
        bank = BocClient(
            bank_http, client_id="synthetic-client", client_secret="synthetic-secret",
            redirect_uri="http://localhost:8000/v1/bank/callback",
            debtor_account_id="sandbox-payer",
        )
        app = create_app(
            db_path=tmp_path / "integrated.sqlite3", owner_token="owner-test-token",
            agent_token="agent-test-token", boc_client=bank, demo_recipient_account_id=HOTEL_ACCOUNT,
        )
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost:8000",
        ) as client:
            proposal = await propose(client)
            approval = await start(client, proposal["proposal_id"])
            result = await callback(client, state_from(approval))
            assert result.status_code == 303
            assert (await client.get(result.headers["location"])).json() == {
                "proposal_id": proposal["proposal_id"], "payment_status": "COMPLETED",
                "bank_reference": "sandbox-ref",
            }
    assert len(calls) == 5


async def test_bank_badstate_ends_the_bound_attempt_without_execution(checkout):
    client, bank = checkout
    proposal_id = (await propose(client))["proposal_id"]
    state = state_from(await start(client, proposal_id))
    params = {"state": state, "error": "badstate"}
    cookies = list(client.cookies.jar)
    client.cookies.clear()
    unbound = await client.get("/v1/bank/callback", params=params, follow_redirects=False)
    assert unbound.status_code == 400
    for cookie in cookies:
        client.cookies.jar.set_cookie(cookie)
    assert (await client.get(f"/v1/payments/{proposal_id}", headers=OWNER)).json()[
        "payment_status"
    ] == "AWAITING_BANK_APPROVAL"

    result = await client.get("/v1/bank/callback", params=params, follow_redirects=False)
    assert result.status_code == 303
    assert (await client.get(result.headers["location"])).json() == {
        "proposal_id": proposal_id,
        "payment_status": "FAILED",
        "failure_code": "BANK_BAD_STATE",
    }
    review = await client.get(f"/v1/payments/{proposal_id}", headers=OWNER)
    assert review.json()["failure_code"] == "BANK_BAD_STATE"
    assert (await callback(client, state)).status_code == 303
    assert bank.executed == []
