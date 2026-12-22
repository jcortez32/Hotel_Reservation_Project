"""Helpers shared by test modules."""

from contextlib import contextmanager

import pytest
from django.db import IntegrityError, transaction


@contextmanager
def violates(constraint_name):
    """Assert that the block fails on the named database constraint.

    Runs the block in a savepoint so the test can keep using the
    database after the expected failure.

    Args:
        constraint_name: The constraint's name, or part of it (Postgres
            generates names for ``unique=True`` fields, such as
            ``accounts_user_email_..._uniq``).
    """
    with pytest.raises(IntegrityError) as exc_info:
        with transaction.atomic():
            yield
    actual = exc_info.value.__cause__.diag.constraint_name
    assert constraint_name in actual, f"expected {constraint_name!r}, got {actual!r}"