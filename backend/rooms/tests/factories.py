"""Factories for rooms models."""

from decimal import Decimal

import factory
from factory.django import DjangoModelFactory

from rooms.models import Amenity, Room, RoomType


class AmenityFactory(DjangoModelFactory):
    """An amenity with a unique name."""

    class Meta:
        model = Amenity

    name = factory.Sequence(lambda n: f"Amenity {n}")


class RoomTypeFactory(DjangoModelFactory):
    """A room type: $100 a night, up to 2 guests."""

    class Meta:
        model = RoomType

    name = factory.Sequence(lambda n: f"Room type {n}")
    base_price = Decimal("100.00")
    max_guests = 2


class RoomFactory(DjangoModelFactory):
    """An active room with a unique number."""

    class Meta:
        model = Room

    room_type = factory.SubFactory(RoomTypeFactory)
    number = factory.Sequence(lambda n: f"{100 + n}")