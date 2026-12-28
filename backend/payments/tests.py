"""Tests for starting payments and handling Stripe webhooks. Stripe itself is faked."""

import hashlib
import hmac
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest
import stripe
from django.contrib.auth import get_user_model
from django.db import connection
from django.utils import timezone
from rest_framework.test import APIClient

from payments import services
from payments.models import Payment
from reservations.models import Reservation
from rooms.models import Room, RoomType

WEBHOOK_SECRET = "whsec_test"


class FakePaymentIntents:
    """Stand-in for Stripe that honours idempotency keys, as the real one does."""

    def __init__(self):
        self.by_key = {}
        self.create_params = []
        self.error = None

    def create(self, params, options):
        if self.error:
            raise self.error
        self.create_params.append(params)
        key = options["idempotency_key"]
        new = SimpleNamespace(
            id=f"pi_{key}",
            client_secret=f"pi_{key}_secret",
            status="requires_payment_method",
            last_payment_error=None,
            latest_charge=None,
        )
        return self.by_key.setdefault(key, new)

    def retrieve(self, intent_id, params=None):
        return next(i for i in self.by_key.values() if i.id == intent_id)


@pytest.fixture
def intents(monkeypatch, settings):
    settings.STRIPE_WEBHOOK_SECRET = WEBHOOK_SECRET
    fake = FakePaymentIntents()
    client = SimpleNamespace(v1=SimpleNamespace(payment_intents=fake))
    monkeypatch.setattr(services, "get_stripe_client", lambda: client)
    return fake


def make_user(name):
    return get_user_model().objects.create_user(name, f"{name}@example.com", "pw")


@pytest.fixture
def guest(db):
    return make_user("guest")


@pytest.fixture
def reservation(guest):
    room_type = RoomType.objects.create(name="Deluxe", base_price=Decimal("120.10"), max_guests=2)
    return Reservation.objects.create(
        guest=guest,
        room=Room.objects.create(room_type=room_type, number="204"),
        check_in=date(2027, 3, 1),
        check_out=date(2027, 3, 3),
        num_guests=2,
        room_capacity=2,
        nightly_price=Decimal("120.10"),
        total_price=Decimal("240.20"),
        hold_expires_at=timezone.now() + timedelta(minutes=15),
    )


@pytest.fixture
def api(guest):
    client = APIClient()
    client.force_authenticate(guest)
    return client


def start(api, reservation):
    return api.post("/api/payments/start/", {"reservation_id": reservation.pk}, format="json")


def send_webhook(intent_id, event_type="payment_intent.succeeded", secret=WEBHOOK_SECRET):
    """Post an event signed the way Stripe signs it."""
    body = json.dumps(
        {
            "id": "evt_1",
            "object": "event",
            "type": event_type,
            "data": {"object": {"id": intent_id, "object": "payment_intent"}},
        }
    )
    now = int(time.time())
    signature = hmac.new(secret.encode(), f"{now}.{body}".encode(), hashlib.sha256).hexdigest()
    return APIClient(enforce_csrf_checks=True).post(
        "/api/payments/webhook/",
        body,
        content_type="application/json",
        headers={"Stripe-Signature": f"t={now},v1={signature}"},
    )


def pay(intent):
    intent.status = "succeeded"
    intent.latest_charge = SimpleNamespace(receipt_url="https://pay.stripe.com/receipts/1")


def decline(intent):
    intent.last_payment_error = SimpleNamespace(message="Your card was declined.")


# --- Starting a payment ---


def test_start_charges_the_reservation_total_in_cents(api, reservation, intents):
    response = start(api, reservation)

    assert response.status_code == 200
    assert response.data["client_secret"].endswith("_secret")
    assert intents.create_params[0]["amount"] == 24020
    payment = Payment.objects.get()
    assert payment.status == "pending"
    assert payment.stripe_payment_intent_id in intents.by_key[payment.idempotency_key].id


def test_starting_twice_reuses_the_same_intent(api, reservation, intents):
    first, second = start(api, reservation), start(api, reservation)

    assert first.data["client_secret"] == second.data["client_secret"]
    assert Payment.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_simultaneous_clicks_create_one_payment(reservation, intents):
    def click(_):
        try:
            return services.start_booking_payment(reservation.pk)[1]
        finally:
            connection.close()

    with ThreadPoolExecutor(5) as pool:
        secrets = set(pool.map(click, range(5)))

    assert len(secrets) == 1
    assert Payment.objects.count() == 1
    assert len(intents.by_key) == 1


def test_retry_after_stripe_outage_uses_the_same_key(api, reservation, intents):
    intents.error = stripe.APIConnectionError("down")
    response = start(api, reservation)
    assert response.status_code == 502
    assert response.data["code"] == "payment_unavailable"
    key = Payment.objects.get().idempotency_key

    intents.error = None
    assert start(api, reservation).status_code == 200
    assert list(intents.by_key) == [key]


def test_cannot_pay_after_the_hold_expires(api, reservation, intents):
    reservation.hold_expires_at = timezone.now() - timedelta(seconds=1)
    reservation.save()

    response = start(api, reservation)

    assert response.status_code == 409
    assert response.data["code"] == "hold_expired"
    assert not Payment.objects.exists()


def test_cannot_pay_twice(api, reservation, intents):
    start(api, reservation)
    intent = next(iter(intents.by_key.values()))
    pay(intent)
    # Stripe has the money but the webhook hasn't arrived yet.
    assert start(api, reservation).data["code"] == "payment_processing"

    send_webhook(intent.id)
    assert start(api, reservation).data["code"] == "already_paid"


def test_cannot_pay_an_old_price(api, reservation, intents):
    start(api, reservation)
    reservation.total_price = Decimal("300.00")
    reservation.save()

    assert start(api, reservation).data["code"] == "price_changed"


def test_canceled_payment_can_be_started_again(api, reservation, intents):
    start(api, reservation)
    next(iter(intents.by_key.values())).status = "canceled"

    assert start(api, reservation).data["code"] == "payment_canceled"
    assert start(api, reservation).status_code == 200
    assert Payment.objects.filter(status="canceled").count() == 1


def test_guests_cannot_touch_other_guests_payments(api, reservation, intents):
    payment_id = start(api, reservation).data["payment"]["id"]
    assert api.get(f"/api/payments/{payment_id}/").status_code == 200

    stranger = APIClient()
    assert start(stranger, reservation).status_code == 403
    stranger.force_authenticate(make_user("stranger"))
    assert start(stranger, reservation).status_code == 404
    assert stranger.get(f"/api/payments/{payment_id}/").status_code == 404


# --- Webhook ---


def test_success_confirms_the_reservation_once(api, reservation, intents):
    start(api, reservation)
    intent = next(iter(intents.by_key.values()))
    pay(intent)

    # Stripe may deliver the same event twice.
    assert send_webhook(intent.id).status_code == 200
    assert send_webhook(intent.id).status_code == 200

    payment = Payment.objects.get()
    reservation.refresh_from_db()
    assert payment.status == "succeeded"
    assert payment.receipt_url == "https://pay.stripe.com/receipts/1"
    assert "needs_refund" not in payment.metadata
    assert reservation.status == "confirmed"


def test_declined_card_keeps_the_hold_and_allows_a_retry(api, reservation, intents):
    first = start(api, reservation)
    intent = next(iter(intents.by_key.values()))
    decline(intent)
    send_webhook(intent.id, "payment_intent.payment_failed")

    payment = Payment.objects.get()
    reservation.refresh_from_db()
    assert (payment.status, payment.failure_message) == ("failed", "Your card was declined.")
    assert reservation.status == "held"

    assert start(api, reservation).data["client_secret"] == first.data["client_secret"]
    pay(intent)
    send_webhook(intent.id)
    # A late "failed" event must not undo the success.
    send_webhook(intent.id, "payment_intent.payment_failed")
    payment.refresh_from_db()
    assert (payment.status, payment.failure_message) == ("succeeded", "")


def test_paying_after_the_room_was_released_is_flagged(api, reservation, intents):
    start(api, reservation)
    reservation.status = "expired"
    reservation.save()
    intent = next(iter(intents.by_key.values()))
    pay(intent)
    send_webhook(intent.id)

    payment = Payment.objects.get()
    reservation.refresh_from_db()
    assert payment.status == "succeeded"
    assert payment.metadata["needs_refund"] is True
    assert reservation.status == "expired"


def test_forged_webhook_is_rejected(api, reservation, intents):
    start(api, reservation)
    intent = next(iter(intents.by_key.values()))
    pay(intent)

    assert send_webhook(intent.id, secret="wrong").status_code == 400
    assert Payment.objects.get().status == "pending"


def test_webhook_is_rejected_when_no_secret_is_configured(db, intents, settings):
    settings.STRIPE_WEBHOOK_SECRET = ""
    assert send_webhook("pi_1", secret="").status_code == 400


def test_unknown_payment_intent_is_ignored(db, intents):
    assert send_webhook("pi_from_stripe_trigger").status_code == 200
