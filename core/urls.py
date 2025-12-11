from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from rest_framework.permissions import AllowAny
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from . import views
from . import test_views

schema_view = get_schema_view(
    openapi.Info(
        title="Multi-tenant API",
        default_version="v1",
        description="API documentation for the multi-tenant Django application",
    ),
    public=True,
    permission_classes=[AllowAny],
)

urlpatterns = [
    path("", views.hello, name="hello"),
    path("initial/", views.initialize_demo, name="initialize_demo"),
    # Auth stuff
    path("api/auth/register/", views.register, name="register"),
    path("api/auth/login/", views.LoginView.as_view(), name="login"),
    path("api/auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path(
        "docs/",
        schema_view.with_ui("swagger", cache_timeout=0),
        name="schema-swagger-ui",
    ),
    path("test/", test_views.test_dashboard, name="test_dashboard"),
    path("test/login/", test_views.test_login, name="test_login"),
    path("test/register/", test_views.test_register, name="test_register"),
    path("test/logout/", test_views.test_logout, name="test_logout"),
    path("test/products/", test_views.test_products, name="test_products"),
    path("test/orders/", test_views.test_orders, name="test_orders"),
]
