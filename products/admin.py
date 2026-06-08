from django.contrib import admin

from .models import Order, OrderItem, Product


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ["unit_price", "total_price"]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["name", "tenant", "price", "stock", "is_active", "created_at"]
    list_filter = ["tenant", "is_active", "created_at"]
    search_fields = ["name", "description", "tenant__store_name"]
    ordering = ["-created_at"]
    filter_horizontal = ["assigned_staff"]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["id", "customer", "tenant", "status", "total_amount", "created_at"]
    list_filter = ["status", "tenant", "created_at"]
    search_fields = ["customer__username", "tenant__store_name"]
    ordering = ["-created_at"]
    inlines = [OrderItemInline]
    readonly_fields = ["total_amount"]


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ["order", "product", "quantity", "unit_price", "total_price"]
    list_filter = ["order__tenant", "product"]
    search_fields = ["order__id", "product__name"]
