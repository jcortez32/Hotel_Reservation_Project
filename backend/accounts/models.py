from django.db import models
from django.contrib.auth.models import AbstractUser

# Create your models here.

class User(AbstractUser):
    """Custom user model for the hotel system.

    Kept minimal for now so fields can be added later without
    swapping the user model.
    """
    pass