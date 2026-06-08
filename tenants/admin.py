from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Tenant, User


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = [
        "store_name",
        "subdomain",
        "contact_email",
        "is_active",
        "created_at",
    ]
    list_filter = ["is_active", "created_at"]
    search_fields = ["store_name", "subdomain", "contact_email"]
    ordering = ["-created_at"]


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ["username", "email", "tenant", "role", "is_staff", "is_active"]
    list_filter = ["role", "tenant", "is_staff", "is_active"]
    search_fields = ["username", "email", "tenant__store_name"]
    ordering = ["-date_joined"]

    fieldsets = BaseUserAdmin.fieldsets + (
        ("Multi-tenant", {"fields": ("tenant", "role", "phone")}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("Multi-tenant", {"fields": ("tenant", "role", "phone")}),
    )
