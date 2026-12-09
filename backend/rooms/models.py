"""Room inventory: amenities, room types and physical rooms."""

from django.db import models
from django.db.models import Q

from core.models import TimeStampedModel


class Amenity(TimeStampedModel):
    """A feature a room type offers, such as Wi-Fi or a balcony."""

    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "amenities"

    def __str__(self):
        return self.name


class RoomType(TimeStampedModel):
    """A category of identical rooms that share a price and capacity.

    Guests book a room type; the system assigns a specific room.
    """

    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    base_price = models.DecimalField(max_digits=10, decimal_places=2)
    max_guests = models.PositiveSmallIntegerField()
    image_url = models.URLField(blank=True)
    amenities = models.ManyToManyField(Amenity, blank=True, related_name="room_types")

    class Meta:
        ordering = ["base_price"]
        constraints = [
            models.CheckConstraint(condition=Q(base_price__gt=0), name="roomtype_price_positive"),
            models.CheckConstraint(condition=Q(max_guests__gte=1), name="roomtype_max_guests_min_1"),
        ]

    def __str__(self):
        return self.name


class Room(TimeStampedModel):
    """A physical room. Its capacity and price come from its room type."""

    room_type = models.ForeignKey(RoomType, on_delete=models.PROTECT, related_name="rooms")
    number = models.CharField(max_length=10, unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["number"]

    def __str__(self):
        return f"Room {self.number} ({self.room_type})"