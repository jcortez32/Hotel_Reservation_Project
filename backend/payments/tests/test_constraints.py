"""Database rules for payments and refunds, including no double charges.

RUN TESTS : pytest payments -v
            add when you migrate the db : --create-db

"""

from decimal import Decimal

import pytest

from core.tests import violates
from payments.models import Payment
from payments.tests.factories import PaymentFactory, RefundFactory
from reservations.tests.factories import ReservationFactory

pytestmark = pytest.mark.django_db

P = Payment.Status


@pytest.mark.parametrize("amount", [Decimal("0"), Decimal("-5")])
def test_payment_amount_must_be_positive(amount):
    with violates("payment_amount_positive"):
        PaymentFactory(amount=amount)


def test_idempotency_key_cannot_be_reused():
    PaymentFactory(idempotency_key="booking-42")
    with violates("idempotency_key"):
        PaymentFactory(idempotency_key="booking-42")


def test_payment_intent_id_unique_but_may_be_empty():
    PaymentFactory(stripe_payment_intent_id=None)
    PaymentFactory(stripe_payment_intent_id=None)  # several unsent payments are fine
    PaymentFactory(stripe_payment_intent_id="pi_1")
    with violates("stripe_payment_intent_id"):
        PaymentFactory(stripe_payment_intent_id="pi_1")


def test_reservation_can_be_charged_successfully_only_once():
    reservation = ReservationFactory()
    PaymentFactory(reservation=reservation, status=P.FAILED)  # a failed try...
    PaymentFactory(reservation=reservation, status=P.SUCCEEDED)  # ...then a successful retry
    with violates("payment_one_successful_booking_charge"):
        PaymentFactory(reservation=reservation, status=P.SUCCEEDED)


def test_modification_charges_do_not_count_against_the_booking_charge():
    reservation = ReservationFactory()
    PaymentFactory(reservation=reservation, status=P.SUCCEEDED)
    PaymentFactory(reservation=reservation, status=P.SUCCEEDED, purpose=Payment.Purpose.MODIFICATION)
    PaymentFactory(reservation=reservation, status=P.SUCCEEDED, purpose=Payment.Purpose.MODIFICATION)


@pytest.mark.parametrize("amount", [Decimal("0"), Decimal("-5")])
def test_refund_amount_must_be_positive(amount):
    with violates("refund_amount_positive"):
        RefundFactory(amount=amount)


def test_refund_id_must_be_unique():
    RefundFactory(stripe_refund_id="re_1")
    with violates("stripe_refund_id"):
        RefundFactory(stripe_refund_id="re_1")