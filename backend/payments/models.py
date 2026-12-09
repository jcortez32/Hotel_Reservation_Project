"""Payments and refunds. Card data lives only in Stripe."""

from django.db import models
from django.db.models import Q

from core.models import TimeStampedModel


class Payment(TimeStampedModel):
    """One Stripe PaymentIntent for a reservation."""

    class Purpose(models.TextChoices):
        BOOKING = "booking", "Initial booking"
        MODIFICATION = "modification", "Modification charge"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"
        CANCELED = "canceled", "Canceled"

    reservation = models.ForeignKey(
        "reservations.Reservation", on_delete=models.PROTECT, related_name="payments"
    )
    purpose = models.CharField(max_length=20, choices=Purpose.choices, default=Purpose.BOOKING)
    stripe_payment_intent_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default="usd")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    failure_message = models.CharField(max_length=255, blank=True)
    receipt_url = models.URLField(max_length=500, blank=True)
    idempotency_key = models.CharField(max_length=255, unique=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name="payment_amount_positive"),
            models.UniqueConstraint(
                fields=["reservation"],
                condition=Q(purpose="booking", status="succeeded"),
                name="payment_one_successful_booking_charge",
            ),
        ]

    def __str__(self):
        return f"Payment {self.pk} {self.amount} {self.currency} ({self.status})"


class Refund(TimeStampedModel):
    """Money returned on a payment after a cancellation or cheaper modification."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"

    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name="refunds")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    stripe_refund_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    reason = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name="refund_amount_positive"),
        ]

    def __str__(self):
        return f"Refund {self.pk} {self.amount} ({self.status})"