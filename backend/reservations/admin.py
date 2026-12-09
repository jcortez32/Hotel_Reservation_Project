from django.contrib import admin

from .models import Reservation


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    """Admin view for reservations."""

    list_display = ["id", "guest", "room", "check_in", "check_out", "status", "total_price"]
    list_filter = ["status", "room__room_type"]
    search_fields = ["guest__email", "room__number"]
    date_hierarchy = "check_in"