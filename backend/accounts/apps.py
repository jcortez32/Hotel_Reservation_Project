"""App config for accounts."""

from django.apps import AppConfig
from django.db.models.signals import post_migrate


class AccountsConfig(AppConfig):
    """Accounts app: users, profiles, roles and saved payment methods."""

    name = "accounts"

    def ready(self):
        """Connect signal handlers."""
        from . import signals

        post_migrate.connect(signals.create_role_groups, sender=self)
