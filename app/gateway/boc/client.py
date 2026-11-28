import json
import re
from dataclasses import dataclass
from time import time
from typing import Any
from urllib.parse import urlencode, urlsplit
from uuid import uuid4

import httpx

BASE_URL = "https://sandbox-apis.bankofcyprus.com/df-boc-org-sb/sb/psd2"
SIGN_URL = "https://sandbox-apis.bankofcyprus.com/df-boc-org-sb/sb/jwssignverifyapi/sign"
LOCAL_APPROVAL_CALLBACK = "http://localhost:8000/v1/bank/callback"
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}")
BEARER_TOKEN = re.compile(r"[A-Za-z0-9._~+/=-]+")


class BocError(RuntimeError):
    """A safe error whose outcome may require reconciliation before retrying."""

    def __init__(self, message: str, *, uncertain: bool = False) -> None:
        super().__init__(message)
        self.uncertain = uncertain


@dataclass(frozen=True)
class InitiatedPayment:
    payment_id: str
    approval_url: str


@dataclass(frozen=True)
class ExecutedPayment:
    code: str
    bank_reference: str | None


class BocClient:
    """Bank of Cyprus sandbox transport for one individually approved transfer."""

    def __init__(
        self,
        http: httpx.Client,
        *,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        debtor_account_id: str,
        debtor_bank_id: str = "",
    ) -> None:
        try:
            callback = urlsplit(redirect_uri)
            is_loopback = callback.hostname in {"localhost", "127.0.0.1", "::1"}
        except ValueError:
            raise ValueError("Invalid BoC callback URI") from None
        if (
            not callback.hostname
            or callback.username is not None
            or callback.fragment
            or not (callback.scheme == "https" or (callback.scheme == "http" and is_loopback))
        ):
            raise ValueError("Invalid BoC callback URI")
        if not client_id.strip() or not client_secret.strip() or not debtor_account_id.strip():
            raise ValueError("BoC sandbox credentials and payer account are required")
        self._http = http
        self._client_id = client_id
        self._client_secret = client_secret
        self._redirect_uri = redirect_uri
        self._debtor = {"bankId": debtor_bank_id, "accountId": debtor_account_id}

    def start_payment(
        self,
        *,
        bank_id: str,
        account_id: str,
        amount_minor: int,
        currency: str,
        reference: str,
        state: str,
    ) -> InitiatedPayment:
        if type(amount_minor) is not int or amount_minor <= 0 or currency != "EUR":
            raise BocError("Expected a positive amount in EUR cents")
        if not account_id.strip() or not reference.strip() or not state.strip():
            raise BocError("Recipient, payment reference, and approval state are required")

        app_token = self._token(grant_type="client_credentials", scope="TPPOAuth2Security")
        signed = self._post_json(
            SIGN_URL,
            "payment signing",
            headers={"Content-Type": "application/json", "tppId": "singpaymentdata"},
            content=self._payment_body(bank_id, account_id, amount_minor, currency, reference),
        )
        payload = signed.get("payload")
        signatures = signed.get("signatures")
        if (
            not isinstance(payload, str)
            or not payload
            or not isinstance(signatures, list)
            or not signatures
            or any(not isinstance(item, dict) or not item.get("signature") for item in signatures)
        ):
            raise BocError("BoC returned an invalid signed payment")

        headers = self._payment_headers(app_token)
        headers.update(
            {
                "customerDevice": "Entoli sandbox",
                "customerIP": "127.0.0.1",
                "customerSessionId": str(uuid4()),
                "loginTimeStamp": headers["timeStamp"],
                "lang": "en",
            }
        )
        result = self._post_json(
            f"{BASE_URL}/v1/payments/initiate",
            "payment initiation",
            changes_payment=True,
            headers=headers,
            json=signed,
        )
        payment = result.get("payment")
        payment_id = payment.get("paymentId") if isinstance(payment, dict) else None
        if (
            result.get("authCodeNeeded") is not True
            or not isinstance(payment_id, str)
            or not IDENTIFIER.fullmatch(payment_id)
        ):
            raise BocError("BoC did not return a usable approval request", uncertain=True)

        return InitiatedPayment(payment_id, self.approval_url(payment_id=payment_id, state=state))

    def approval_url(self, *, payment_id: str, state: str) -> str:
        if not IDENTIFIER.fullmatch(payment_id) or not state.strip():
            raise BocError("A valid payment ID and approval state are required")
        query = urlencode(
            {
                "response_type": "code",
                "redirect_uri": self._redirect_uri,
                "scope": "UserOAuth2Security",
                "client_id": self._client_id,
                "paymentid": payment_id,
                "state": state,
            }
        )
        # BoC sandbox approval succeeded with the registered URI sent literally (not percent-encoded). The localhost
        # callback was verified that way; any other callback, such as a hosted one, is sent the same way. The URI has
        # no query or fragment (checked at startup), so nothing in it needs encoding.
        encoded_callback = urlencode({"redirect_uri": self._redirect_uri})
        query = query.replace(encoded_callback, f"redirect_uri={self._redirect_uri}", 1)
        return f"{BASE_URL}/oauth2/authorize?{query}"

    def complete_payment(self, *, payment_id: str, code: str) -> ExecutedPayment:
        if not IDENTIFIER.fullmatch(payment_id) or not code.strip():
            raise BocError("A valid payment ID and authorization code are required")
        user_token = self._token(
            grant_type="authorization_code",
            scope="UserOAuth2Security",
            code=code,
            redirect_uri=self._redirect_uri,
        )
        result = self._post_json(
            f"{BASE_URL}/v1/payments/{payment_id}/execute",
            "payment execution",
            changes_payment=True,
            headers=self._payment_headers(user_token),
            json={},
        )
        reference = result.get("refNumber")
        if result.get("code") != "CPLT" or not isinstance(reference, str) or not IDENTIFIER.fullmatch(reference):
            raise BocError("BoC did not confirm payment completion", uncertain=True)
        return ExecutedPayment(code="CPLT", bank_reference=reference)

    def _payment_body(
        self, bank_id: str, account_id: str, amount_minor: int, currency: str, reference: str,
    ) -> str:
        # Emit the exact minor-unit value as a JSON number without a float conversion.
        units, cents = divmod(amount_minor, 100)
        fields = json.dumps(
            {
                "debtor": self._debtor,
                "creditor": {"bankId": bank_id, "accountId": account_id},
                "paymentDetails": reference,
            }
        )
        total = f'{units}.{cents:02d}, "currency": {json.dumps(currency)}'
        return fields.removesuffix("}") + ', "transactionAmount": {"amount": ' + total + "}}"

    def _token(self, **form: str) -> str:
        result = self._post_json(
            f"{BASE_URL}/oauth2/token",
            "token request",
            data={"client_id": self._client_id, "client_secret": self._client_secret, **form},
        )
        token = result.get("access_token")
        if not isinstance(token, str) or not BEARER_TOKEN.fullmatch(token):
            raise BocError("BoC did not return a usable access token")
        return token

    @staticmethod
    def _payment_headers(token: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "journeyId": str(uuid4()),
            "timeStamp": str(int(time())),
        }

    def _post_json(
        self, url: str, operation: str, *, changes_payment: bool = False, **options: Any,
    ) -> dict[str, Any]:
        try:
            response = self._http.post(url, follow_redirects=False, **options)
        except httpx.RequestError:
            raise BocError(f"BoC {operation} could not be reached", uncertain=changes_payment) from None
        if not response.is_success:
            uncertain = changes_payment and response.status_code not in {401, 403}
            raise BocError(f"BoC {operation} returned HTTP {response.status_code}", uncertain=uncertain)
        try:
            result = response.json()
        except ValueError:
            raise BocError(f"BoC {operation} returned invalid JSON", uncertain=changes_payment) from None
        if not isinstance(result, dict):
            raise BocError(f"BoC {operation} returned an invalid response", uncertain=changes_payment)
        return result
