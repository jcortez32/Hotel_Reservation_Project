from django.contrib import admin

from .models import Amenity, Room, RoomType

# Register your models here.

@admin.register(Amenity)
class AmenityAdmin(admin.ModelAdmin):
    """Admin view for amenities."""

    search_fields = ["name"]


@admin.register(RoomType)
class RoomTypeAdmin(admin.ModelAdmin):
    """Admin view for room types."""

    list_display = ["name", "base_price", "max_guests"]
    filter_horizontal = ["amenities"]


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    """Admin view for rooms."""

    list_display = ["number", "room_type", "is_active"]
    list_filter = ["room_type", "is_active"]