"""Database rules for users, profiles and saved payment methods.

RUN TESTS : pytest accounts -v
            add when you migrate the db : --create-db

"""

import pytest
from django.contrib.auth.models import Group

from accounts.models import Profile
from accounts.tests.factories import SavedPaymentMethodFactory, UserFactory
from core.tests import violates

pytestmark = pytest.mark.django_db


def test_new_user_gets_profile_and_guest_role():
    user = UserFactory()
    assert Profile.objects.filter(user=user).exists()
    assert list(user.groups.values_list("name", flat=True)) == ["Guest"]


def test_role_groups_exist():
    names = set(Group.objects.values_list("name", flat=True))
    assert {"Guest", "Manager", "Admin"} <= names


def test_email_must_be_unique():
    UserFactory(email="same@example.com")
    with violates("email"):
        UserFactory(email="same@example.com")


def test_user_has_only_one_profile():
    user = UserFactory()  # the signal already created one
    with violates("user_id"):
        Profile.objects.create(user=user)


def test_stripe_customer_id_unique_but_many_users_may_have_none():
    a, b = UserFactory(), UserFactory()
    assert a.profile.stripe_customer_id is None
    assert b.profile.stripe_customer_id is None  # two empty IDs are fine
    a.profile.stripe_customer_id = "cus_123"
    a.profile.save()
    b.profile.stripe_customer_id = "cus_123"
    with violates("stripe_customer_id"):
        b.profile.save()


def test_payment_method_id_must_be_unique():
    SavedPaymentMethodFactory(stripe_payment_method_id="pm_1")
    with violates("stripe_payment_method_id"):
        SavedPaymentMethodFactory(stripe_payment_method_id="pm_1")


def test_only_one_default_payment_method_per_user():
    user = UserFactory()
    SavedPaymentMethodFactory(user=user, is_default=True)
    SavedPaymentMethodFactory(user=user, is_default=False)  # extra non-default cards are fine
    SavedPaymentMethodFactory(is_default=True)  # another user's default is fine
    with violates("spm_one_default_per_user"):
        SavedPaymentMethodFactory(user=user, is_default=True)


@pytest.mark.parametrize("month", [0, 13])
def test_expiry_month_must_be_1_to_12(month):
    with violates("spm_valid_exp_month"):
        SavedPaymentMethodFactory(exp_month=month)