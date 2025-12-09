from django.urls import path
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from . import views

schema_view = get_schema_view(
    openapi.Info(
        title="Multi-tenant API",
        default_version="v1",
        description="API documentation for the multi-tenant Django application",
    ),
    public=True,
)

urlpatterns = [
    path("api/hello/", views.hello_world, name="hello_world"),
    path(
        "docs/",
        schema_view.with_ui("swagger", cache_timeout=0),
        name="schema-swagger-ui",
    ),
]
