"""Factories for accounts models."""

import factory
from factory.django import DjangoModelFactory

from accounts.models import SavedPaymentMethod, User


class UserFactory(DjangoModelFactory):
    """A user with a unique username and email."""

    class Meta:
        model = User

    username = factory.Sequence(lambda n: f"user{n}")
    email = factory.LazyAttribute(lambda o: f"{o.username}@example.com")


class SavedPaymentMethodFactory(DjangoModelFactory):
    """A saved Stripe card."""

    class Meta:
        model = SavedPaymentMethod

    user = factory.SubFactory(UserFactory)
    stripe_payment_method_id = factory.Sequence(lambda n: f"pm_test_{n}")
    brand = "visa"
    last4 = "4242"
    exp_month = 12
    exp_year = 2030