from tenants.models import Tenant


class TenantMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.tenant = None
        request.tenant_id = None

        if hasattr(request, "user") and request.user.is_authenticated:
            request.tenant = request.user.tenant
            request.tenant_id = request.user.tenant_id

        elif hasattr(request, "META"):
            host = request.META.get("HTTP_HOST", "")
            subdomain = host.split(".")[0] if "." in host else None

            if subdomain:
                try:
                    request.tenant = Tenant.objects.get(
                        subdomain=subdomain, is_active=True
                    )
                    request.tenant_id = request.tenant.id
                except Tenant.DoesNotExist:
                    pass

        response = self.get_response(request)
        return response
