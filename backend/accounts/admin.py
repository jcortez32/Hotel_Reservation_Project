from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User, Profile, SavedPaymentMethod

# Register your models here.

admin.site.register(User, UserAdmin)

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    """Admin view for profiles."""

    list_display = ["user", "phone", "stripe_customer_id"]
    search_fields = ["user__email", "user__username"]


@admin.register(SavedPaymentMethod)
class SavedPaymentMethodAdmin(admin.ModelAdmin):
    """Admin view for saved payment methods."""

    list_display = ["user", "brand", "last4", "exp_month", "exp_year", "is_default"]