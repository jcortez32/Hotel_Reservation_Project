"""Database rules for amenities, room types and rooms.

RUN TESTS : pytest rooms -v
            add when you migrate the db : --create-db

"""

from decimal import Decimal

import pytest
from django.db.models import ProtectedError

from core.tests import violates
from reservations.tests.factories import ReservationFactory
from rooms.tests.factories import AmenityFactory, RoomFactory, RoomTypeFactory

pytestmark = pytest.mark.django_db


def test_amenity_name_must_be_unique():
    AmenityFactory(name="Wi-Fi")
    with violates("name"):
        AmenityFactory(name="Wi-Fi")


def test_room_type_name_must_be_unique():
    RoomTypeFactory(name="Deluxe")
    with violates("name"):
        RoomTypeFactory(name="Deluxe")


@pytest.mark.parametrize("price", [Decimal("0"), Decimal("-10")])
def test_room_type_price_must_be_positive(price):
    with violates("roomtype_price_positive"):
        RoomTypeFactory(base_price=price)


def test_room_type_needs_at_least_one_guest():
    with violates("roomtype_max_guests_min_1"):
        RoomTypeFactory(max_guests=0)


def test_room_number_must_be_unique():
    RoomFactory(number="101")
    with violates("number"):
        RoomFactory(number="101")


def test_cannot_delete_room_type_that_has_rooms():
    room = RoomFactory()
    with pytest.raises(ProtectedError):
        room.room_type.delete()


def test_cannot_delete_room_that_has_reservations():
    reservation = ReservationFactory()
    with pytest.raises(ProtectedError):
        reservation.room.delete()


def test_room_type_amenities_link_both_ways():
    wifi = AmenityFactory(name="Wi-Fi")
    room_type = RoomTypeFactory()
    room_type.amenities.add(wifi)
    assert list(wifi.room_types.all()) == [room_type]