from rest_framework import viewsets
from .models import Product
from .serializers import ProductSerializer
from core.permissions import IsOwnerOrStaffOrReadOnly, IsSameTenant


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
