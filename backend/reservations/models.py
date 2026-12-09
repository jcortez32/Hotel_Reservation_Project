"""Reservations and the database rules that prevent double-booking."""

from django.conf import settings
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateRangeField, RangeBoundary, RangeOperators
from django.db import models
from django.db.models import F, Func, Q

from core.models import TimeStampedModel


class DateRange(Func):
    """SQL ``daterange(start, end, bounds)`` expression."""

    function = "daterange"
    output_field = DateRangeField()


class Reservation(TimeStampedModel):
    """A guest's stay in one specific room.

    ``room_capacity`` and ``nightly_price`` are copied from the room type
    at booking time: a check constraint can't read another table, and
    later price changes must not alter existing bookings.
    """

    class Status(models.TextChoices):
        HELD = "held", "Held (awaiting payment)"
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"
        EXPIRED = "expired", "Expired"

    ACTIVE_STATUSES = (Status.HELD, Status.CONFIRMED)

    guest = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="reservations"
    )
    room = models.ForeignKey("rooms.Room", on_delete=models.PROTECT, related_name="reservations")
    check_in = models.DateField()
    check_out = models.DateField()
    num_guests = models.PositiveSmallIntegerField()
    room_capacity = models.PositiveSmallIntegerField()
    nightly_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.HELD)
    hold_expires_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-check_in"]
        indexes = [
            models.Index(fields=["room", "check_in", "check_out"]),
            models.Index(fields=["status"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(check_out__gt=F("check_in")), name="res_checkout_after_checkin"
            ),
            models.CheckConstraint(
                condition=Q(num_guests__gte=1) & Q(num_guests__lte=F("room_capacity")),
                name="res_guests_within_capacity",
            ),
            models.CheckConstraint(
                condition=Q(nightly_price__gte=0) & Q(total_price__gte=0),
                name="res_prices_not_negative",
            ),
            models.CheckConstraint(
                condition=~Q(status="held") | Q(hold_expires_at__isnull=False),
                name="res_held_has_expiry",
            ),
            ExclusionConstraint(
                name="res_no_overlapping_stays",
                expressions=[
                    (DateRange("check_in", "check_out", RangeBoundary()), RangeOperators.OVERLAPS),
                    ("room", RangeOperators.EQUAL),
                ],
                condition=Q(status__in=["held", "confirmed"]),
            ),
        ]

    def __str__(self):
        return f"#{self.pk} {self.room} {self.check_in}→{self.check_out} ({self.status})"

    @property
    def nights(self):
        """Number of nights in the stay."""
        return (self.check_out - self.check_in).days