from django.contrib.auth.models import AbstractUser
from django.db import models


class Tenant(models.Model):
    store_name = models.CharField(max_length=255, unique=True)
    subdomain = models.CharField(max_length=255, unique=True)
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=20)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.store_name


class User(AbstractUser):
    ROLE_CHOICES = [
        ("owner", "Store Owner"),
        ("staff", "Staff"),
        ("customer", "Customer"),
    ]

    tenant = models.ForeignKey(
        Tenant, on_delete=models.CASCADE, related_name="users", null=True, blank=True
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, blank=True)
    phone = models.CharField(max_length=20, blank=True)

    def __str__(self):
        if self.tenant:
            return f"{self.username} ({self.role}) @ {self.tenant.store_name}"
        return f"{self.username} (superuser)"
