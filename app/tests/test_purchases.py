import asyncio
from datetime import datetime, timezone

import httpx
import pytest

from gateway.purchases import (
    IdempotencyConflict,
    IntentNotFound,
    ProposalRequest,
    PurchaseRepository,
)

OWNER = "demo-owner"
AGENT = "demo-agent"
RECIPIENT = "synthetic-account-4321"
NOW = datetime(2026, 11, 27, 18, tzinfo=timezone.utc)


def proposal(quote_id="quote_hotel_01", amount=18000, account=RECIPIENT, *,
             origin="https://demo-hotel.example", checkout="https://demo-hotel.example/checkout/42", visited=None):
    return ProposalRequest.model_validate(
        {
            "intent_id": "intent_hotel_01",
            "quote_id": quote_id,
            "merchant_origin": origin,
            "checkout_url": checkout,
            **({"evidence": {"navigation": [{"url": url} for url in visited]}} if visited else {}),
            "proposed_payment": {
                "recipient": {"bank_id": "BCYPCY2N", "account_id": account},
                "amount_minor": amount,
                "currency": "EUR",
            },
        }
    )


@pytest.fixture
def repo(tmp_path):
    database = PurchaseRepository(tmp_path / "entoli.db", now=lambda: NOW)
    database.seed_demo(owner_id=OWNER, recipient_account_id=RECIPIENT)
    return database


@pytest.mark.parametrize(
    ("submitted", "decision", "codes"),
    [
        (proposal(), "CLEAR", set()),
        (proposal("quote_hotel_02", 22500), "HOLD", {"OVER_BUDGET"}),
        (proposal(account="other-recipient"), "BLOCK", {"RECIPIENT_MISMATCH"}),
        (proposal("unknown-quote"), "HOLD", {"QUOTE_UNAVAILABLE"}),
        (proposal("quote_hotel_expired"), "HOLD", {"QUOTE_EXPIRED"}),
        (proposal("quote_hotel_different_dates"), "HOLD", {"DETAILS_MISMATCH"}),
        (proposal(amount=0), "BLOCK", {"INVALID_AMOUNT", "AMOUNT_MISMATCH"}),
        (proposal("quote_hotel_02", 22500, "wrong"), "BLOCK", {"RECIPIENT_MISMATCH", "OVER_BUDGET"}),
    ],
)
def test_classifies_a_proposal_against_independent_records(repo, submitted, decision, codes):
    saved, created = repo.create(OWNER, AGENT, "proposal-key", submitted)

    assert created
    assert saved.decision == decision
    assert {reason.code for reason in saved.reasons} == codes
    review = saved.public_response()
    assert review["payment_status"] == "NOT_STARTED"
    if "QUOTE_UNAVAILABLE" in codes:
        assert review["review"]["masked_recipient"] is None
        assert review["review"]["masked_proposed_recipient"] == "••••4321"


def test_clear_proposal_preserves_checked_values_for_bank_and_masks_reviews(repo):
    saved, _ = repo.create(OWNER, AGENT, "proposal-key", proposal())

    checked = repo.get_for_owner(saved.proposal_id, OWNER)
    assert checked is not None
    assert checked.purchase_id == "purchase_hotel_01"
    assert checked.quote_id == "quote_hotel_01"
    assert checked.checked_recipient.account_id == RECIPIENT
    assert checked.amount_minor == 18000
    assert checked.currency == "EUR"
    assert checked.quote_expires_at.tzinfo is not None

    review = checked.public_response()
    assert review["review"]["check_in"] == "2026-12-12"
    assert review["review"]["check_out"] == "2026-12-14"
    assert review["review"]["masked_recipient"] == "••••4321"
    assert RECIPIENT not in str(review)


def test_replay_is_immutable_and_reused_key_with_changed_input_conflicts(repo):
    first, creation = repo.create(OWNER, AGENT, "proposal-key", proposal())
    replay, retry = repo.create(OWNER, AGENT, "proposal-key", proposal())

    assert creation and not retry
    assert replay == first
    with pytest.raises(IdempotencyConflict):
        repo.create(OWNER, AGENT, "proposal-key", proposal(amount=17000))


def test_intent_and_proposal_are_scoped_to_authenticated_actor(repo):
    saved, _ = repo.create(OWNER, AGENT, "proposal-key", proposal())

    assert repo.get_for_owner(saved.proposal_id, "different-owner") is None
    assert repo.get_for_actor(saved.proposal_id, OWNER, "different-agent") is None
    assert repo.get_for_actor(saved.proposal_id, OWNER, AGENT) == saved
    with pytest.raises(IntentNotFound):
        repo.create("different-owner", AGENT, "proposal-key", proposal())


def test_conflicting_bank_attempt_blocks_a_fresh_proposal(tmp_path):
    calls = []

    def conflict(owner_id, purchase_id, quote_id):
        calls.append((owner_id, purchase_id, quote_id))
        return True

    repo = PurchaseRepository(tmp_path / "entoli.db", conflict, now=lambda: NOW)
    repo.seed_demo(owner_id=OWNER, recipient_account_id=RECIPIENT)
    saved, _ = repo.create(OWNER, AGENT, "proposal-key", proposal())

    assert calls == [(OWNER, "purchase_hotel_01", "quote_hotel_01")]
    assert saved.decision == "BLOCK"
    assert [reason.code for reason in saved.reasons] == ["DUPLICATE_PAYMENT"]


def test_quotes_expire_at_their_expiration_timestamp(tmp_path):
    clock = [NOW]
    repo = PurchaseRepository(tmp_path / "entoli.db", now=lambda: clock[0])
    repo.seed_demo(owner_id=OWNER, recipient_account_id=RECIPIENT)
    clean, _ = repo.create(OWNER, AGENT, "before", proposal())

    clock[0] = clean.quote_expires_at
    expired, _ = repo.create(OWNER, AGENT, "after", proposal())

    assert expired.decision == "HOLD"
    assert [reason.code for reason in expired.reasons] == ["QUOTE_EXPIRED"]


@pytest.fixture
def http_app(repo):
    from fastapi import FastAPI, HTTPException, Request

    from gateway.auth import Actor, require_actor, require_agent
    from gateway.purchases.routes import router

    class StubAttempts:
        status = {"payment_status": "NOT_STARTED"}

        def status_for(self, _proposal_id):
            return self.status

    def actor(request: Request):
        return Actor(OWNER, request.headers.get("X-Test-Agent"))

    def agent(request: Request):
        candidate = actor(request)
        if candidate.agent_id is None:
            raise HTTPException(403)
        return candidate

    app = FastAPI()
    app.state.purchases = repo
    app.state.attempts = StubAttempts()
    app.dependency_overrides.update({require_actor: actor, require_agent: agent})
    app.include_router(router)
    return app


def test_routes_create_and_replay_a_proposal_with_scoped_reads(http_app):
    async def exercise():
        transport = httpx.ASGITransport(app=http_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://entoli.test") as client:
            headers = {"X-Test-Agent": AGENT, "Idempotency-Key": "http-key"}
            response = await client.post("/v1/payments", json=proposal().model_dump(), headers=headers)
            assert response.status_code == 201

            replay = await client.post("/v1/payments", json=proposal().model_dump(), headers=headers)
            assert replay.status_code == 200
            assert replay.json() == response.json()

            path = "/v1/payments/" + response.json()["proposal_id"]
            other_agent = await client.get(path, headers={"X-Test-Agent": "another-agent"})
            assert other_agent.status_code == 404
            assert (await client.get(path)).json() == response.json()

            http_app.state.attempts.status = {
                "payment_status": "COMPLETED",
                "bank_reference": "synthetic-ref",
                "access_token": "fixture-must-not-leak",
            }
            review = (await client.get(path)).json()
            assert review["payment_status"] == "COMPLETED"
            assert review["bank_reference"] == "synthetic-ref"
            assert "fixture-must-not-leak" not in str(review)

    asyncio.run(exercise())


def test_routes_require_agent_identity_key_and_well_formed_input(http_app):
    async def exercise():
        transport = httpx.ASGITransport(app=http_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://entoli.test") as client:
            payload = proposal().model_dump()
            owner_attempt = await client.post("/v1/payments", json=payload, headers={"Idempotency-Key": "k"})
            assert owner_attempt.status_code == 403
            no_key = await client.post("/v1/payments", json=payload, headers={"X-Test-Agent": AGENT})
            assert no_key.status_code == 422

            payload["proposed_payment"]["amount_minor"] = 18000.0
            headers = {"X-Test-Agent": AGENT, "Idempotency-Key": "k"}
            assert (await client.post("/v1/payments", json=payload, headers=headers)).status_code == 422

            first = await client.post("/v1/payments", json=proposal().model_dump(), headers=headers)
            assert first.status_code == 201
            conflict = await client.post("/v1/payments", json=proposal(amount=1).model_dump(), headers=headers)
            assert conflict.status_code == 409

    asyncio.run(exercise())


def test_seeded_recipient_cannot_silently_change(repo):
    repo.seed_demo(owner_id=OWNER, recipient_account_id=RECIPIENT)
    repo.seed_demo(owner_id=OWNER)
    with pytest.raises(ValueError, match="fresh demo database"):
        repo.seed_demo(owner_id=OWNER, recipient_account_id="different-configured-account")

    saved, _ = repo.create(OWNER, AGENT, "original-still-valid", proposal())
    assert saved.decision == "CLEAR"


# -- the payment must be tied to the merchant's own site ---------------------------------------------------


@pytest.mark.parametrize(
    ("submitted", "decision", "codes"),
    [
        (proposal(origin="https://Demo-Hotel.example/"), "CLEAR", set()),  # the same site, spelled differently
        (proposal(origin="https://demo-hotel.example.evil.test", checkout="https://demo-hotel.example.evil.test/c"),
         "BLOCK", {"ORIGIN_MISMATCH"}),
        (proposal(origin="https://demo-hotel.example:8443", checkout="https://demo-hotel.example:8443/c"),
         "BLOCK", {"ORIGIN_MISMATCH"}),
        (proposal(origin="https://demo-hotel.example.evil.test"), "BLOCK", {"ORIGIN_MISMATCH", "CHECKOUT_OFF_ORIGIN"}),
        (proposal(checkout="https://pay.other.example/checkout/42"), "HOLD", {"CHECKOUT_OFF_ORIGIN"}),
        (proposal(visited=["https://demo-hotel.example/", "https://demo-hotel.example/rooms"]), "CLEAR", set()),
        (proposal(visited=["https://demo-hotel.example/", "https://cheap-rooms.example/deal"]), "HOLD", {"UNUSUAL_NAVIGATION"}),
    ],
)
def test_the_site_is_checked_against_the_quote_store(repo, submitted, decision, codes):
    saved, _ = repo.create(OWNER, AGENT, "site-check", submitted)
    assert saved.decision == decision
    assert {reason.code for reason in saved.reasons} == codes
    assert saved.review.merchant_origin == submitted.merchant_origin  # the claimed site is shown, normalised


def test_a_merchant_without_a_registered_site_is_held(repo):
    import sqlite3

    with sqlite3.connect(repo.db_path) as db:
        db.execute("UPDATE merchant_quotes SET data = json_remove(data, '$.origin') WHERE quote_id = 'quote_hotel_01'")
    saved, _ = repo.create(OWNER, AGENT, "unknown-site", proposal())
    assert saved.decision == "HOLD" and [reason.code for reason in saved.reasons] == ["UNKNOWN_MERCHANT"]


def test_a_site_trail_can_only_add_a_reason_never_clear_one(repo):
    wrong_recipient = proposal(account="someone-else", visited=["https://demo-hotel.example/"])
    saved, _ = repo.create(OWNER, AGENT, "trail", wrong_recipient)
    assert saved.decision == "BLOCK"  # a clean trail does not soften a Block


@pytest.mark.parametrize("origin", ["http://demo-hotel.example", "https://demo-hotel.example/rooms",
                                    "https://user:pw@demo-hotel.example", "demo-hotel.example", "https://demo-hotel.example?x=1"])
def test_an_origin_must_be_an_https_origin_and_nothing_more(origin):
    with pytest.raises(ValueError):
        proposal(origin=origin)


def test_a_checkout_url_must_be_https():
    with pytest.raises(ValueError):
        proposal(checkout="http://demo-hotel.example/checkout")
