from django.contrib import admin

from .models import Payment, Refund

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    """Admin view for payments."""

    list_display = ["id", "reservation", "purpose", "amount", "status", "created_at"]
    list_filter = ["status", "purpose"]


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    """Admin view for refunds."""

    list_display = ["id", "payment", "amount", "status", "created_at"]
    list_filter = ["status"]
