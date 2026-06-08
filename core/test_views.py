import requests
from django.contrib import messages
from django.shortcuts import redirect, render

API_BASE = "http://127.0.0.1:8000"


def get_auth_header(request):
    token = request.session.get("access_token")
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}


def get_user_data(request):
    return request.session.get("user_data")


def test_login(request):
    if get_user_data(request):
        return redirect("test_dashboard")

    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        try:
            response = requests.post(
                f"{API_BASE}/api/auth/login/",
                json={"username": username, "password": password},
                timeout=10,
            )

            if response.status_code == 200:
                data = response.json()
                request.session["access_token"] = data["access"]
                request.session["refresh_token"] = data["refresh"]

                import base64
                import json

                payload = data["access"].split(".")[1]
                payload += "=" * (4 - len(payload) % 4)
                user_info = json.loads(base64.urlsafe_b64decode(payload))

                request.session["user_data"] = {
                    "username": user_info.get("username"),
                    "role": user_info.get("role"),
                    "tenant_id": user_info.get("tenant_id"),
                    "user_id": user_info.get("user_id"),
                }

                messages.success(request, f"Welcome back, {username}!")
                return redirect("test_dashboard")
            else:
                messages.error(request, response.json().get("detail", "Login failed"))
        except requests.exceptions.RequestException as e:
            messages.error(request, f"Connection error: {e}")

    return render(request, "login.html")


def test_register(request):
    if get_user_data(request):
        return redirect("test_dashboard")

    if request.method == "POST":
        data = {
            "tenant_subdomain": request.POST.get("tenant_subdomain"),
            "username": request.POST.get("username"),
            "email": request.POST.get("email"),
            "password": request.POST.get("password"),
            "password_confirm": request.POST.get("password_confirm"),
            "first_name": request.POST.get("first_name", ""),
            "last_name": request.POST.get("last_name", ""),
            "phone": request.POST.get("phone", ""),
        }

        try:
            response = requests.post(
                f"{API_BASE}/api/auth/register/", json=data, timeout=10
            )

            if response.status_code == 201:
                messages.success(request, "Registration successful! Please login.")
                return redirect("test_login")
            else:
                error = response.json()
                messages.error(request, f"Registration failed: {error}")
        except requests.exceptions.RequestException as e:
            messages.error(request, f"Connection error: {e}")

    from tenants.models import Tenant

    tenants = Tenant.objects.filter(is_active=True).values_list("subdomain", flat=True)

    return render(request, "register.html", {"tenants": list(tenants)})


def test_logout(request):
    request.session.flush()
    messages.success(request, "Logged out successfully")
    return redirect("test_login")


def test_dashboard(request):
    user_data = get_user_data(request)
    if not user_data:
        return redirect("test_login")

    headers = get_auth_header(request)
    stats = {"products_count": 0, "orders_count": 0}
    recent_orders = []

    try:
        resp = requests.get(f"{API_BASE}/api/products/", headers=headers, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            stats["products_count"] = data.get("count", len(data.get("results", [])))

        resp = requests.get(f"{API_BASE}/api/orders/", headers=headers, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            stats["orders_count"] = data.get("count", len(data.get("results", [])))
            recent_orders = data.get("results", [])[:5]
    except requests.exceptions.RequestException:
        messages.error(request, "Could not fetch data from API")

    return render(
        request,
        "dashboard.html",
        {
            "user_data": user_data,
            "stats": stats,
            "recent_orders": recent_orders,
        },
    )


def test_products(request):
    user_data = get_user_data(request)
    if not user_data:
        return redirect("test_login")

    headers = get_auth_header(request)

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "create":
            data = {
                "name": request.POST.get("name"),
                "description": request.POST.get("description"),
                "price": request.POST.get("price"),
                "stock": request.POST.get("stock"),
            }
            try:
                resp = requests.post(
                    f"{API_BASE}/api/products/", headers=headers, json=data, timeout=10
                )
                if resp.status_code == 201:
                    messages.success(request, "Product created successfully!")
                else:
                    messages.error(request, f"Error: {resp.json()}")
            except requests.exceptions.RequestException as e:
                messages.error(request, f"Connection error: {e}")

        elif action == "delete":
            product_id = request.POST.get("product_id")
            try:
                resp = requests.delete(
                    f"{API_BASE}/api/products/{product_id}/",
                    headers=headers,
                    timeout=10,
                )
                if resp.status_code == 204:
                    messages.success(request, "Product deleted!")
                else:
                    messages.error(request, f"Error: {resp.text}")
            except requests.exceptions.RequestException as e:
                messages.error(request, f"Connection error: {e}")

        return redirect("test_products")

    params = {}
    if request.GET.get("search"):
        params["search"] = request.GET.get("search")
    if request.GET.get("min_price"):
        params["min_price"] = request.GET.get("min_price")
    if request.GET.get("max_price"):
        params["max_price"] = request.GET.get("max_price")
    if request.GET.get("in_stock"):
        params["in_stock"] = request.GET.get("in_stock")
    if request.GET.get("page"):
        params["page"] = request.GET.get("page")

    products = []
    pagination = None

    try:
        resp = requests.get(
            f"{API_BASE}/api/products/", headers=headers, params=params, timeout=10
        )
        if resp.status_code == 200:
            data = resp.json()
            products = data.get("results", [])
            if data.get("next") or data.get("previous"):
                current_page = int(request.GET.get("page", 1))
                total_pages = (data.get("count", 0) + 9) // 10
                pagination = {
                    "current": current_page,
                    "total": total_pages,
                    "next": current_page + 1 if data.get("next") else None,
                    "previous": current_page - 1 if data.get("previous") else None,
                }
    except requests.exceptions.RequestException as e:
        messages.error(request, f"Connection error: {e}")

    return render(
        request,
        "products.html",
        {
            "user_data": user_data,
            "products": products,
            "pagination": pagination,
        },
    )


def test_orders(request):
    user_data = get_user_data(request)
    if not user_data:
        return redirect("test_login")

    headers = get_auth_header(request)

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "place_order":
            items_text = request.POST.get("items", "")
            items = []
            for line in items_text.strip().split("\n"):
                if "," in line:
                    parts = line.strip().split(",")
                    if len(parts) == 2:
                        items.append(
                            {"product_id": int(parts[0]), "quantity": int(parts[1])}
                        )

            data = {
                "shipping_address": request.POST.get("shipping_address"),
                "items": items,
            }

            try:
                resp = requests.post(
                    f"{API_BASE}/api/orders/place_order/",
                    headers=headers,
                    json=data,
                    timeout=10,
                )
                if resp.status_code == 201:
                    messages.success(request, "Order placed successfully!")
                else:
                    messages.error(request, f"Error: {resp.json()}")
            except requests.exceptions.RequestException as e:
                messages.error(request, f"Connection error: {e}")

        elif action == "update_status":
            order_id = request.POST.get("order_id")
            new_status = request.POST.get("new_status")

            try:
                resp = requests.post(
                    f"{API_BASE}/api/orders/{order_id}/update-status/",
                    headers=headers,
                    json={"status": new_status},
                    timeout=10,
                )
                if resp.status_code == 200:
                    messages.success(request, f"Order status updated to {new_status}!")
                else:
                    messages.error(request, f"Error: {resp.json()}")
            except requests.exceptions.RequestException as e:
                messages.error(request, f"Connection error: {e}")

        return redirect("test_orders")

    params = {}
    if request.GET.get("status"):
        params["status"] = request.GET.get("status")
    if request.GET.get("page"):
        params["page"] = request.GET.get("page")

    orders = []
    pagination = None

    try:
        resp = requests.get(
            f"{API_BASE}/api/orders/", headers=headers, params=params, timeout=10
        )
        if resp.status_code == 200:
            data = resp.json()
            orders = data.get("results", [])
            if data.get("next") or data.get("previous"):
                current_page = int(request.GET.get("page", 1))
                total_pages = (data.get("count", 0) + 9) // 10
                pagination = {
                    "current": current_page,
                    "total": total_pages,
                    "next": current_page + 1 if data.get("next") else None,
                    "previous": current_page - 1 if data.get("previous") else None,
                }
    except requests.exceptions.RequestException as e:
        messages.error(request, f"Connection error: {e}")

    return render(
        request,
        "orders.html",
        {
            "user_data": user_data,
            "orders": orders,
            "pagination": pagination,
        },
    )
