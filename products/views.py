from django.db import transaction
from django_filters import rest_framework as filters
from drf_yasg.utils import swagger_auto_schema
from rest_framework import serializers as drf_serializers
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from core.permissions import CanManageOrder, IsOwnerOrStaffOrRO, IsSameTenant

from .models import Order, OrderItem, Product
from .serializers import OrderCreateSerializer, OrderSerializer, ProductSerializer


class ProductFilter(filters.FilterSet):
    min_price = filters.NumberFilter(field_name="price", lookup_expr="gte")
    max_price = filters.NumberFilter(field_name="price", lookup_expr="lte")
    in_stock = filters.BooleanFilter(method="filter_in_stock")

    class Meta:
        model = Product
        fields = ["is_active", "min_price", "max_price", "in_stock"]

    def filter_in_stock(self, queryset, name, value):
        if value:
            return queryset.filter(stock__gt=0)
        return queryset.filter(stock=0)


class OrderFilter(filters.FilterSet):
    created_after = filters.DateTimeFilter(field_name="created_at", lookup_expr="gte")
    created_before = filters.DateTimeFilter(field_name="created_at", lookup_expr="lte")

    class Meta:
        model = Order
        fields = ["status", "created_after", "created_before"]


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [IsSameTenant, IsOwnerOrStaffOrRO]
    filterset_class = ProductFilter
    search_fields = ["name", "description"]
    ordering_fields = ["name", "price", "stock", "created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        user = self.request.user
        queryset = Product.objects.filter(tenant_id=user.tenant_id)

        if user.role == "staff" and self.action not in ["list", "retrieve"]:
            queryset = queryset.filter(assigned_staff=user)

        return queryset

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.user.tenant)


class OrderStatusUpdateSerializer(drf_serializers.Serializer):
    status = drf_serializers.ChoiceField(
        choices=Order.STATUS_CHOICES, help_text="New status for the order"
    )


class AssignStaffSerializer(drf_serializers.Serializer):
    staff_id = drf_serializers.IntegerField(
        help_text="ID of the staff member to assign"
    )


class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [IsSameTenant, CanManageOrder]
    filterset_class = OrderFilter
    search_fields = ["customer__username", "shipping_address"]
    ordering_fields = ["created_at", "total_amount", "status"]
    ordering = ["-created_at"]

    STATUS_TRANSITIONS = {
        "pending": ["confirmed", "cancelled"],
        "confirmed": ["processing", "cancelled"],
        "processing": ["shipped", "cancelled"],
        "shipped": ["delivered"],
        "delivered": [],
        "cancelled": [],
    }

    def get_queryset(self):
        user = self.request.user
        queryset = Order.objects.filter(tenant_id=user.tenant_id)

        if user.role == "customer":
            queryset = queryset.filter(customer=user)
        elif user.role == "staff":
            queryset = queryset.filter(assigned_staff=user)

        return queryset.select_related("customer").prefetch_related("items")

    @swagger_auto_schema(
        method="post",
        request_body=OrderStatusUpdateSerializer,
        responses={200: OrderSerializer},
    )
    @action(detail=True, methods=["post"], url_path="update-status")
    def update_status(self, request, pk=None):
        order = self.get_object()
        user = request.user

        if user.role == "customer":
            return Response(
                {"error": "Customers cannot update order status"},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = OrderStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["status"]

        allowed_transitions = self.STATUS_TRANSITIONS.get(order.status, [])
        if new_status not in allowed_transitions:
            return Response(
                {
                    "error": f"Cannot transition from '{order.status}' to '{new_status}'",
                    "allowed_transitions": allowed_transitions,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        order.status = new_status
        order.save()

        return Response(
            {
                "message": f"Order status updated to '{new_status}'",
                "order": OrderSerializer(order).data,
            }
        )

    @swagger_auto_schema(
        method="post",
        request_body=AssignStaffSerializer,
        responses={200: OrderSerializer},
    )
    @action(detail=True, methods=["post"], url_path="assign-staff")
    def assign_staff(self, request, pk=None):
        order = self.get_object()
        user = request.user

        if user.role != "owner":
            return Response(
                {"error": "Only owners can assign staff to orders"},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = AssignStaffSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        staff_id = serializer.validated_data["staff_id"]

        from tenants.models import User

        try:
            staff = User.objects.get(
                id=staff_id, tenant_id=user.tenant_id, role="staff"
            )
        except User.DoesNotExist:
            return Response(
                {"error": "Staff member not found in your tenant"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        order.assigned_staff = staff
        order.save()

        return Response(
            {
                "message": f"Order assigned to {staff.username}",
                "order": OrderSerializer(order).data,
            }
        )

    @swagger_auto_schema(
        method="post",
        request_body=OrderCreateSerializer,
        responses={201: OrderSerializer},
    )
    @action(detail=False, methods=["post"])
    def place_order(self, request):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user
        if user.role != "customer":
            return Response(
                {"error": "Only customers can place orders"},
                status=status.HTTP_403_FORBIDDEN,
            )

        items_data = serializer.validated_data["items"]
        shipping_address = serializer.validated_data["shipping_address"]

        total_amount = 0
        order_items = []

        with transaction.atomic():
            for item_data in items_data:
                try:
                    product = Product.objects.select_for_update().get(
                        id=item_data["product_id"],
                        tenant_id=user.tenant_id,
                        is_active=True,
                    )
                except Product.DoesNotExist:
                    return Response(
                        {"error": f"Product {item_data['product_id']} not found"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                quantity = item_data["quantity"]
                if product.stock < quantity:
                    return Response(
                        {"error": f"Insufficient stock for {product.name}"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                product.stock -= quantity
                product.save()

                order_items.append(
                    {
                        "product": product,
                        "quantity": quantity,
                        "unit_price": product.price,
                    }
                )
                total_amount += product.price * quantity

            from django.db.models import Count, Q

            from tenants.models import User

            staff_with_counts = (
                User.objects.filter(tenant_id=user.tenant_id, role="staff")
                .annotate(
                    pending_orders=Count(
                        "assigned_orders",
                        filter=Q(
                            assigned_orders__status__in=[
                                "pending",
                                "confirmed",
                                "processing",
                            ]
                        ),
                    )
                )
                .order_by("pending_orders")
            )

            assigned_staff = staff_with_counts.first()

            order = Order.objects.create(
                tenant=user.tenant,
                customer=user,
                total_amount=total_amount,
                shipping_address=shipping_address,
                assigned_staff=assigned_staff,
            )

            for item in order_items:
                OrderItem.objects.create(
                    order=order,
                    product=item["product"],
                    quantity=item["quantity"],
                    unit_price=item["unit_price"],
                )

        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
