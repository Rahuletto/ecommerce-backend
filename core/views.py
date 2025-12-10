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
