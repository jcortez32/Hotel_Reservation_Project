"""User accounts, profiles and saved payment methods."""

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Q

from core.models import TimeStampedModel


class User(AbstractUser):
    """Custom user for the hotel system.

    Roles (Guest, Manager, Admin) are Django groups, not a column, so
    DRF permission classes can check ``user.groups``.
    """

    email = models.EmailField("email address", unique=True)


class Profile(TimeStampedModel):
    """Details about a user that authentication doesn't need."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    phone = models.CharField(max_length=20, blank=True)
    preferences = models.JSONField(default=dict, blank=True)
    stripe_customer_id = models.CharField(max_length=255, unique=True, null=True, blank=True)

    def __str__(self):
        return f"Profile of {self.user}"


class SavedPaymentMethod(TimeStampedModel):
    """A card or wallet saved in Stripe.

    Only Stripe's ID and display details are stored; card numbers and
    CVCs never reach this system.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="payment_methods"
    )
    stripe_payment_method_id = models.CharField(max_length=255, unique=True)
    brand = models.CharField(max_length=30)
    last4 = models.CharField(max_length=4)
    exp_month = models.PositiveSmallIntegerField()
    exp_year = models.PositiveSmallIntegerField()
    is_default = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=Q(is_default=True),
                name="spm_one_default_per_user",
            ),
            models.CheckConstraint(
                condition=Q(exp_month__gte=1, exp_month__lte=12), name="spm_valid_exp_month"
            ),
        ]

    def __str__(self):
        return f"{self.brand} •••• {self.last4}"