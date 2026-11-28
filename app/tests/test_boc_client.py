import json
from decimal import Decimal
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest

from gateway.boc.client import BocClient, BocError

BASE_URL = "https://sandbox-apis.bankofcyprus.com/df-boc-org-sb/sb/psd2"
SIGN_URL = "https://sandbox-apis.bankofcyprus.com/df-boc-org-sb/sb/jwssignverifyapi/sign"
REDIRECT_URI = "https://localhost/entoli/callback"
SIGNED = {"payload": "fixture-opaque-json", "signatures": [{"signature": "fixture-signature"}]}


def make_client(handler):
    http = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=True)
    return BocClient(
        http,
        client_id="test-client",
        client_secret="test-secret",
        redirect_uri=REDIRECT_URI,
        debtor_account_id="test-payer",
    )


def start(client, **overrides):
    fields = {
        "bank_id": "BCYPCY2N",
        "account_id": "test-hotel",
        "amount_minor": 18001,
        "currency": "EUR",
        "reference": "ENTOLI-HOTEL-001",
        "state": "browser+state=/&",
    }
    return client.start_payment(**(fields | overrides))


@pytest.mark.parametrize("initiation_status", [200, 201])
def test_start_signs_exact_amount_and_builds_browser_url(initiation_status):
    requests = []

    def respond(request):
        requests.append(request)
        if request.url == BASE_URL + "/oauth2/token":
            assert request.headers["content-type"] == "application/x-www-form-urlencoded"
            assert parse_qs(request.content.decode()) == {
                "client_id": ["test-client"],
                "client_secret": ["test-secret"],
                "grant_type": ["client_credentials"],
                "scope": ["TPPOAuth2Security"],
            }
            return httpx.Response(200, json={"access_token": "app-token", "expires_in": 3600})
        if request.url == SIGN_URL:
            assert request.headers["tppId"] == "singpaymentdata"
            assert request.headers["content-type"] == "application/json"
            assert json.loads(request.content, parse_float=Decimal) == {
                "debtor": {"bankId": "", "accountId": "test-payer"},
                "creditor": {"bankId": "BCYPCY2N", "accountId": "test-hotel"},
                "transactionAmount": {"amount": Decimal("180.01"), "currency": "EUR"},
                "paymentDetails": "ENTOLI-HOTEL-001",
            }
            return httpx.Response(200, json=SIGNED)
        assert request.method == "POST"
        assert request.url == BASE_URL + "/v1/payments/initiate"
        assert request.headers["authorization"] == "Bearer app-token"
        assert json.loads(request.content) == SIGNED
        for header in (
            "journeyId", "timeStamp", "customerDevice", "customerIP",
            "customerSessionId", "loginTimeStamp",
        ):
            assert request.headers[header]
        return httpx.Response(
            initiation_status,
            json={"authCodeNeeded": True, "payment": {"paymentId": "payment-42", "charges": []}},
        )

    client = make_client(respond)
    result = start(client)
    assert len(requests) == 3
    assert result.payment_id == "payment-42"
    assert result.approval_url == client.approval_url(
        payment_id="payment-42", state="browser+state=/&",
    )
    browser_url = urlsplit(result.approval_url)
    assert browser_url._replace(query="").geturl() == BASE_URL + "/oauth2/authorize"
    assert parse_qs(browser_url.query) == {
        "response_type": ["code"],
        "redirect_uri": [REDIRECT_URI],
        "scope": ["UserOAuth2Security"],
        "client_id": ["test-client"],
        "paymentid": ["payment-42"],
        "state": ["browser+state=/&"],
    }
    assert "test-secret" not in result.approval_url


def test_complete_exchanges_code_and_executes_the_saved_payment():
    requests = []

    def respond(request):
        requests.append(request)
        if request.url == BASE_URL + "/oauth2/token":
            assert parse_qs(request.content.decode()) == {
                "client_id": ["test-client"],
                "client_secret": ["test-secret"],
                "grant_type": ["authorization_code"],
                "scope": ["UserOAuth2Security"],
                "code": ["test+one-time/code"],
                "redirect_uri": [REDIRECT_URI],
            }
            return httpx.Response(200, json={"access_token": "user-token"})
        assert request.method == "POST"
        assert request.url == BASE_URL + "/v1/payments/payment-42/execute"
        assert request.headers["authorization"] == "Bearer user-token"
        assert request.headers["journeyId"]
        assert request.headers["timeStamp"]
        assert json.loads(request.content) == {}
        return httpx.Response(200, json={"code": "CPLT", "refNumber": "sandbox-ref-42"})

    payment = make_client(respond).complete_payment(
        payment_id="payment-42", code="test+one-time/code",
    )
    assert len(requests) == 2
    assert payment.code == "CPLT"
    assert payment.bank_reference == "sandbox-ref-42"


def test_pre_payment_auth_failure_is_definite_and_redacted():
    def respond(request):
        assert request.url == BASE_URL + "/oauth2/token"
        return httpx.Response(503, text="upstream accidentally echoed test-secret")

    with pytest.raises(BocError) as error:
        start(make_client(respond))
    assert not error.value.uncertain
    assert "test-secret" not in str(error.value)


def test_malformed_signature_prevents_initiation():
    requests = []

    def respond(request):
        requests.append(request.url)
        if request.url == BASE_URL + "/oauth2/token":
            return httpx.Response(200, json={"access_token": "app-token"})
        return httpx.Response(200, json={"payload": "missing signatures"})

    with pytest.raises(BocError) as error:
        start(make_client(respond))
    assert not error.value.uncertain
    assert requests == [BASE_URL + "/oauth2/token", SIGN_URL]


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(502, text="upstream echoed test-secret"),
        httpx.Response(200, text="not JSON"),
        httpx.Response(200, json={"authCodeNeeded": False, "payment": {"paymentId": "payment-42"}}),
        httpx.Response(200, json={"authCodeNeeded": True, "payment": {}}),
    ],
)
def test_ambiguous_initiation_does_not_report_definite_failure(response):
    def respond(request):
        if request.url == BASE_URL + "/oauth2/token":
            return httpx.Response(200, json={"access_token": "app-token"})
        if request.url == SIGN_URL:
            return httpx.Response(200, json=SIGNED)
        return response

    with pytest.raises(BocError) as error:
        start(make_client(respond))
    assert error.value.uncertain
    assert "test-secret" not in str(error.value)


@pytest.mark.parametrize("phase", ["initiation", "execution"])
def test_side_effect_timeout_requires_reconciliation(phase):
    requests = []

    def respond(request):
        requests.append(request.url)
        if request.url == BASE_URL + "/oauth2/token":
            return httpx.Response(200, json={"access_token": "token"})
        if request.url == SIGN_URL:
            return httpx.Response(200, json=SIGNED)
        raise httpx.ReadTimeout("upstream timeout echoed test-secret", request=request)

    client = make_client(respond)
    with pytest.raises(BocError) as error:
        if phase == "initiation":
            start(client)
        else:
            client.complete_payment(payment_id="payment-42", code="callback-code")
    assert error.value.uncertain
    assert "test-secret" not in str(error.value)
    assert len(requests) == (3 if phase == "initiation" else 2)


@pytest.mark.parametrize("body", [{"code": "CPLT"}, {"code": "PDNG"}, {"code": "unexpected"}])
def test_execution_requires_confirmed_code_and_reference(body):
    def respond(request):
        if request.url == BASE_URL + "/oauth2/token":
            return httpx.Response(200, json={"access_token": "user-token"})
        return httpx.Response(200, json=body)

    with pytest.raises(BocError) as error:
        make_client(respond).complete_payment(payment_id="payment-42", code="callback-code")
    assert error.value.uncertain


def test_explicit_unauthorized_execution_is_definite():
    def respond(request):
        if request.url == BASE_URL + "/oauth2/token":
            return httpx.Response(200, json={"access_token": "user-token"})
        return httpx.Response(403)

    with pytest.raises(BocError) as error:
        make_client(respond).complete_payment(payment_id="payment-42", code="callback-code")
    assert not error.value.uncertain


def test_token_request_refuses_to_follow_redirect_and_keeps_body_private():
    requests = []

    def respond(request):
        requests.append(request.url)
        return httpx.Response(307, headers={"Location": "https://other.test/path"})

    with pytest.raises(BocError) as error:
        start(make_client(respond))
    assert not error.value.uncertain
    assert requests == [BASE_URL + "/oauth2/token"]


def test_invalid_payment_id_cannot_change_the_execute_path():
    def respond(request):
        pytest.fail("Bank request should not run before validating the payment ID")

    with pytest.raises(BocError) as error:
        make_client(respond).complete_payment(payment_id="../manage", code="callback-code")
    assert not error.value.uncertain


def test_exact_cent_precision_before_bank_signing():
    def respond(request):
        if request.url == BASE_URL + "/oauth2/token":
            return httpx.Response(200, json={"access_token": "app-token"})
        if request.url == SIGN_URL:
            payout = json.loads(request.content, parse_float=Decimal)
            assert payout["transactionAmount"]["amount"] == Decimal("90071992547409.93")
            return httpx.Response(200, json=SIGNED)
        return httpx.Response(
            201,
            json={"authCodeNeeded": True, "payment": {"paymentId": "payment-42"}},
        )

    start(make_client(respond), amount_minor=9_007_199_254_740_993)


@pytest.mark.parametrize(
    ("redirect_uri", "expected_field"),
    [
        (
            "http://localhost:8000/v1/bank/callback",
            "redirect_uri=http://localhost:8000/v1/bank/callback",
        ),
        (
            REDIRECT_URI,
            "redirect_uri=https://localhost/entoli/callback",
        ),
        (  # a hosted callback: the encoded form is what BoC rejected with badstate, so it goes out literally too
            "https://entoli-0af3.onrender.com/v1/bank/callback",
            "redirect_uri=https://entoli-0af3.onrender.com/v1/bank/callback",
        ),
    ],
)
def test_approval_url_sends_the_registered_redirect_literally(redirect_uri, expected_field):
    with httpx.Client() as http:
        client = BocClient(
            http, client_id="test-client", client_secret="test-secret", redirect_uri=redirect_uri,
            debtor_account_id="test-payer",
        )
        query = urlsplit(client.approval_url(payment_id="payment-42", state="session+state=&")).query
    assert expected_field in query.split("&")
    assert parse_qs(query)["redirect_uri"] == [redirect_uri]
    assert parse_qs(query)["state"] == ["session+state=&"]
