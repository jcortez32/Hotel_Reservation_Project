"""Database rules for reservations, including no double-booking.

These tests write straight to the database, skipping any Python
validation, to prove Postgres itself rejects bad data.

RUN TESTS : pytest reservations -v
            add when you migrate the db : --create-db

"""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from core.tests import violates
from reservations.models import Reservation
from reservations.tests.factories import ReservationFactory
from rooms.tests.factories import RoomFactory

pytestmark = pytest.mark.django_db

S = Reservation.Status
OVERLAP = "res_no_overlapping_stays"


# --- Dates, capacity, prices, holds -----------------------------------------


@pytest.mark.parametrize(
    "check_in, check_out",
    [
        (date(2027, 1, 10), date(2027, 1, 10)),  # same day
        (date(2027, 1, 10), date(2027, 1, 9)),  # check-out before check-in
    ],
)
def test_check_out_must_be_after_check_in(check_in, check_out):
    with violates("res_checkout_after_checkin"):
        ReservationFactory(check_in=check_in, check_out=check_out, total_price=Decimal("0"))


def test_guest_count_cannot_exceed_room_capacity():
    room = RoomFactory(room_type__max_guests=2)
    ReservationFactory(room=room, num_guests=2)  # exactly at capacity is fine
    with violates("res_guests_within_capacity"):
        ReservationFactory(
            room=room, num_guests=3, check_in=date(2027, 2, 1), check_out=date(2027, 2, 2)
        )


def test_guest_count_must_be_at_least_one():
    with violates("res_guests_within_capacity"):
        ReservationFactory(num_guests=0)


@pytest.mark.parametrize("field", ["nightly_price", "total_price"])
def test_prices_cannot_be_negative(field):
    with violates("res_prices_not_negative"):
        ReservationFactory(**{field: Decimal("-1")})


def test_held_reservation_must_have_expiry():
    with violates("res_held_has_expiry"):
        ReservationFactory(status=S.HELD, hold_expires_at=None)


def test_confirmed_reservation_does_not_need_expiry():
    assert ReservationFactory(status=S.CONFIRMED, hold_expires_at=None).pk


# --- No double-booking ------------------------------------------------------
# Existing stay in every test below: Jan 10 -> Jan 14 (nights of 10, 11, 12, 13).


@pytest.fixture
def room_with_stay():
    """A room with a confirmed stay from Jan 10 to Jan 14."""
    room = RoomFactory()
    ReservationFactory(room=room, check_in=date(2027, 1, 10), check_out=date(2027, 1, 14))
    return room


@pytest.mark.parametrize(
    "check_in, check_out",
    [
        (date(2027, 1, 10), date(2027, 1, 14)),  # identical dates
        (date(2027, 1, 8), date(2027, 1, 11)),  # overlaps the start
        (date(2027, 1, 13), date(2027, 1, 16)),  # overlaps the end
        (date(2027, 1, 11), date(2027, 1, 12)),  # inside the existing stay
        (date(2027, 1, 5), date(2027, 1, 20)),  # surrounds the existing stay
    ],
)
@pytest.mark.parametrize("status", [S.CONFIRMED, S.HELD])
def test_overlapping_stay_in_same_room_is_blocked(room_with_stay, check_in, check_out, status):
    with violates(OVERLAP):
        ReservationFactory(
            room=room_with_stay, check_in=check_in, check_out=check_out, status=status
        )


@pytest.mark.parametrize(
    "check_in, check_out",
    [
        (date(2027, 1, 14), date(2027, 1, 16)),  # checks in the day the last guest leaves
        (date(2027, 1, 7), date(2027, 1, 10)),  # checks out the day the next guest arrives
    ],
)
def test_back_to_back_stays_are_allowed(room_with_stay, check_in, check_out):
    assert ReservationFactory(room=room_with_stay, check_in=check_in, check_out=check_out).pk


def test_same_dates_in_a_different_room_are_allowed(room_with_stay):
    other_room = RoomFactory(room_type=room_with_stay.room_type)
    assert ReservationFactory(
        room=other_room, check_in=date(2027, 1, 10), check_out=date(2027, 1, 14)
    ).pk


@pytest.mark.parametrize("status", [S.CANCELLED, S.EXPIRED])
def test_inactive_stays_do_not_block_the_room(room_with_stay, status):
    assert ReservationFactory(
        room=room_with_stay, check_in=date(2027, 1, 10), check_out=date(2027, 1, 14), status=status
    )


def test_cancelling_frees_the_room():
    room = RoomFactory()
    first = ReservationFactory(room=room)
    first.status = S.CANCELLED
    first.save()
    assert ReservationFactory(room=room).pk  # same dates now succeed


def test_expired_hold_cannot_be_revived_into_a_taken_room():
    room = RoomFactory()
    stale = ReservationFactory(room=room, status=S.EXPIRED)
    ReservationFactory(room=room)  # someone else books the dates
    stale.status = S.CONFIRMED
    with violates(OVERLAP):
        stale.save()


def test_changing_dates_into_a_taken_range_is_blocked(room_with_stay):
    later = ReservationFactory(
        room=room_with_stay, check_in=date(2027, 1, 20), check_out=date(2027, 1, 22)
    )
    later.check_in = date(2027, 1, 12)
    with violates(OVERLAP):
        later.save()


def test_a_stay_can_change_its_own_dates():
    stay = ReservationFactory(check_in=date(2027, 1, 10), check_out=date(2027, 1, 14))
    stay.check_out = date(2027, 1, 15)  # overlaps only its own old dates
    stay.save()
    stay.refresh_from_db()
    assert stay.check_out == date(2027, 1, 15)


def test_hold_with_future_expiry_blocks_until_it_is_released():
    room = RoomFactory()
    hold = ReservationFactory(
        room=room, status=S.HELD, hold_expires_at=timezone.now() + timedelta(minutes=15)
    )
    with violates(OVERLAP):
        ReservationFactory(room=room)
    hold.status = S.EXPIRED
    hold.save()
    assert ReservationFactory(room=room).pk