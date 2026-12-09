"""App config for accounts."""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Accounts app: users, profiles, roles and saved payment methods."""

    name = "accounts"

    def ready(self):
        """Connect signal handlers."""
        from . import signals  # noqa: F401