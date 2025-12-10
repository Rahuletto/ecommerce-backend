from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction

from .models import Product, Order, OrderItem
from .serializers import ProductSerializer, OrderSerializer, OrderCreateSerializer
from core.permissions import IsOwnerOrStaffOrReadOnly, IsSameTenant, CanManageOrder


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [IsSameTenant, IsOwnerOrStaffOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        queryset = Product.objects.filter(tenant_id=user.tenant_id)

        if user.role == "staff" and self.action not in ["list", "retrieve"]:
            queryset = queryset.filter(assigned_staff=user)

        return queryset

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.user.tenant)


class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [IsSameTenant, CanManageOrder]

    def get_queryset(self):
        user = self.request.user
        queryset = Order.objects.filter(tenant_id=user.tenant_id)

        if user.role == "customer":
            queryset = queryset.filter(customer=user)
        elif user.role == "staff":
            queryset = queryset.filter(assigned_staff=user)

        return queryset.select_related("customer").prefetch_related("items")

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
                    product = Product.objects.get(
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
                if product.stock_quantity < quantity:
                    return Response(
                        {"error": f"Insufficient stock for {product.name}"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                product.stock_quantity -= quantity
                product.save()

                order_items.append(
                    {
                        "product": product,
                        "quantity": quantity,
                        "unit_price": product.price,
                    }
                )
                total_amount += product.price * quantity

            order = Order.objects.create(
                tenant=user.tenant,
                customer=user,
                total_amount=total_amount,
                shipping_address=shipping_address,
            )

            for item in order_items:
                OrderItem.objects.create(
                    order=order,
                    product=item["product"],
                    quantity=item["quantity"],
                    unit_price=item["unit_price"],
                )

        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
