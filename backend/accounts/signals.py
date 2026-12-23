"""Signals that set up roles and new users."""

from django.conf import settings
from django.contrib.auth.models import Group
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Profile

ROLE_NAMES = ("Guest", "Manager", "Admin")


def create_role_groups(sender, using="default", **kwargs):
    """Make sure every role group exists.

    Connected to ``post_migrate`` in ``AccountsConfig.ready``. Django sends
    that signal after every ``migrate`` and after tests marked
    ``transaction=True`` empty the database, so the groups always come back.

    Args:
        sender: The accounts app config.
        using: The alias of the database that was just migrated or emptied.
        **kwargs: Other arguments Django sends with the signal.
    """
    for name in ROLE_NAMES:
        Group.objects.using(using).get_or_create(name=name)


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def set_up_new_user(sender, instance, created, **kwargs):
    """Give every new user a profile and the Guest role."""
    if not created:
        return
    Profile.objects.get_or_create(user=instance)
    guest, _ = Group.objects.get_or_create(name="Guest")
    instance.groups.add(guest)
