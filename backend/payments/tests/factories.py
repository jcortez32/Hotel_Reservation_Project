"""Factories for payments and refunds."""

from decimal import Decimal

import factory
from factory.django import DjangoModelFactory

from payments.models import Payment, Refund
from reservations.tests.factories import ReservationFactory


class PaymentFactory(DjangoModelFactory):
    """A pending booking payment."""

    class Meta:
        model = Payment

    reservation = factory.SubFactory(ReservationFactory)
    amount = Decimal("200.00")
    idempotency_key = factory.Sequence(lambda n: f"idem-{n}")


class RefundFactory(DjangoModelFactory):
    """A pending refund."""

    class Meta:
        model = Refund

    payment = factory.SubFactory(PaymentFactory)
    amount = Decimal("50.00")