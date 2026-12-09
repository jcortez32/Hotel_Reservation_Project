"""Signals that set up new users."""

from django.conf import settings
from django.contrib.auth.models import Group
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Profile


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def set_up_new_user(sender, instance, created, **kwargs):
    """Give every new user a profile and the Guest role."""
    if not created:
        return
    Profile.objects.get_or_create(user=instance)
    guest, _ = Group.objects.get_or_create(name="Guest")
    instance.groups.add(guest)