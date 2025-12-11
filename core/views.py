from core.permissions import IsOwner
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status, serializers
from rest_framework_simplejwt.views import TokenObtainPairView
from drf_yasg.utils import swagger_auto_schema

from tenants.models import Tenant
from .serializers import UserRegistrationSerializer, UserTokenObtainPairSerializer


class RegisterRequestSerializer(serializers.Serializer):
    tenant_subdomain = serializers.CharField(help_text="Subdomain of the store")
    username = serializers.CharField()
    email = serializers.EmailField()
    password = serializers.CharField(min_length=8)
    password_confirm = serializers.CharField()
    first_name = serializers.CharField(required=False)
    last_name = serializers.CharField(required=False)
    phone = serializers.CharField(required=False)


@api_view(["GET"])
@permission_classes([AllowAny])
def hello(request):
    return Response({"message": "Hello, World!"})


@swagger_auto_schema(method="post", request_body=RegisterRequestSerializer)
@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    tenant_subdomain = request.data.get("tenant_subdomain")

    if not tenant_subdomain:
        return Response(
            {"error": "tenant_subdomain is required"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        tenant = Tenant.objects.get(subdomain=tenant_subdomain, is_active=True)
    except Tenant.DoesNotExist:
        return Response(
            {"error": "Store not found or inactive"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    serializer = UserRegistrationSerializer(
        data=request.data,
        context={"tenant": tenant},
    )

    if serializer.is_valid():
        user = serializer.save()
        return Response(
            {
                "message": "Registration successful",
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "tenant": tenant.store_name,
                },
            },
            status=status.HTTP_201_CREATED,
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(TokenObtainPairView):
    serializer_class = UserTokenObtainPairSerializer


@api_view(["GET", "POST"])
@permission_classes([IsOwner])
def initialize_demo(request):
    from tenants.models import User
    from products.models import Product

    if Tenant.objects.exists():
        return Response(
            {
                "message": "Already initialized",
                "tenant": "demo",
                "users": {
                    "owner": {"username": "owner", "password": "owner123"},
                    "staff": {"username": "staff", "password": "staff123"},
                    "customer": {"username": "customer", "password": "customer123"},
                },
            }
        )

    tenant = Tenant.objects.create(
        store_name="Demo Store",
        subdomain="demo",
        contact_email="demo@example.com",
        contact_phone="1234567890",
    )
    owner = User.objects.create_user(
        username="owner",
        email="owner@demo.com",
        password="owner123",
        tenant=tenant,
        role="owner",
    )

    staff = User.objects.create_user(
        username="staff",
        email="staff@demo.com",
        password="staff123",
        tenant=tenant,
        role="staff",
    )

    customer = User.objects.create_user(
        username="customer",
        email="customer@demo.com",
        password="customer123",
        tenant=tenant,
        role="customer",
    )

    products = [
        {
            "name": "Laptop",
            "description": "High-performance laptop",
            "price": 999.99,
            "stock": 10,
        },
        {
            "name": "Headphones",
            "description": "Wireless noise-canceling headphones",
            "price": 199.99,
            "stock": 25,
        },
        {
            "name": "Keyboard",
            "description": "Mechanical gaming keyboard",
            "price": 149.99,
            "stock": 15,
        },
        {
            "name": "Mouse",
            "description": "Ergonomic wireless mouse",
            "price": 49.99,
            "stock": 30,
        },
        {
            "name": "Monitor",
            "description": "27-inch 4K display",
            "price": 449.99,
            "stock": 8,
        },
    ]

    for p in products:
        Product.objects.create(tenant=tenant, **p)

    return Response(
        {
            "message": "Demo data initialized successfully",
            "tenant": {
                "name": tenant.store_name,
                "subdomain": tenant.subdomain,
            },
            "users": {
                "owner": {"username": "owner", "password": "owner123"},
                "staff": {"username": "staff", "password": "staff123"},
                "customer": {"username": "customer", "password": "customer123"},
            },
            "products_created": len(products),
        },
        status=status.HTTP_201_CREATED,
    )
