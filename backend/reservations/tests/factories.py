"""Factories for reservations."""

from datetime import date, timedelta

import factory
from django.utils import timezone
from factory.django import DjangoModelFactory

from accounts.tests.factories import UserFactory
from reservations.models import Reservation
from rooms.tests.factories import RoomFactory


class ReservationFactory(DjangoModelFactory):
    """A confirmed 2-night stay; capacity and price copied from the room type."""

    class Meta:
        model = Reservation

    guest = factory.SubFactory(UserFactory)
    room = factory.SubFactory(RoomFactory)
    check_in = date(2027, 1, 10)
    check_out = date(2027, 1, 12)
    num_guests = 1
    status = Reservation.Status.CONFIRMED
    room_capacity = factory.LazyAttribute(lambda o: o.room.room_type.max_guests)
    nightly_price = factory.LazyAttribute(lambda o: o.room.room_type.base_price)
    total_price = factory.LazyAttribute(lambda o: o.nightly_price * (o.check_out - o.check_in).days)
    hold_expires_at = factory.LazyAttribute(
        lambda o: (
            timezone.now() + timedelta(minutes=15) if o.status == Reservation.Status.HELD else None
        )
    )