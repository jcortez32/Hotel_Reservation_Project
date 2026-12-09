"""Shared abstract models."""
from django.db import models

# Create your models here.

class TimeStampedModel(models.Model):
    """Abstract base that adds created/updated timestamps."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True