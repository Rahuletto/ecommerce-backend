# E-Commerce Backend

This is a multi-tenant e-commerce backend built with Django, Django REST Framework, and JWT authentication. Multiple vendors (tenants) can host their stores on a shared platform, each managing their own products, orders, and customers independently.

## Screenshots

![alt text](images/swagger.png)
![alt text](images/test.png)

## Setup

### Prerequisites

- Python 3.12+
- uv (used in this proj) [Recommended]

#### If Docker

```bash
docker compose up --build
```

Access at <http://localhost:8000>

### Installation

1. Clone the repository:

```bash
git clone https://github.com/rahuletto/ecommerce-backend.git
cd ecommerce-backend
```

2. Install dependencies:

```bash
uv sync
```

3. Set up environment variables:

```bash
cp .env.example .env
```

Then add yo secret key into `.env`
 Generate one using `get_random_secret_key` from `django.core.management.utils`

```python
from django.core.management.utils import get_random_secret_key
print(get_random_secret_key())
```

4. Run migrations:

```bash
uv run manage.py migrate
```

5. Create a superuser:

```bash
uv run manage.py createsuperuser
```

6. Start the development server:

```bash
uv run manage.py runserver
```

7. Access the application:
   - API Documentation: <http://127.0.0.1:8000/docs/>
   - Admin Panel: <http://127.0.0.1:8000/admin/>
   - UI Interface: <http://127.0.0.1:8000/test/>

## Quick Start (Preferred)

Visit `/initial/` to automatically create demo data:

- Demo tenant with subdomain "demo"
- Creates sample users: owner/owner123, staff/staff123, customer/customer123
- 5 sample products

Then go to `/test/login/` and login with any of the demo credentials.

## Manual Setup

1. Login to admin panel and create a Tenant (store)
2. Register users via `/api/auth/register/` or create them in admin
3. Start using the API

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register/` | Register a new user |
| POST | `/api/auth/login/` | Login and get auth tokens |
| POST | `/api/auth/refresh/` | Refresh access token |

### Products

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/products/` | List all products (pages and filtrs) |
| POST | `/api/products/` | Create a product (owner/staff) |
| GET | `/api/products/{id}/` | Get product details |
| PUT | `/api/products/{id}/` | Update product (owner/staff) |
| DELETE | `/api/products/{id}/` | Delete product (owner/staff) |

Query parameters: `?search=`, `?min_price=`, `?max_price=`, `?in_stock=`, `?ordering=`

### Orders

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/orders/` | List orders (filtered by role) |
| POST | `/api/orders/place_order/` | Place a new order (customer only) |
| GET | `/api/orders/{id}/` | Get order details |
| POST | `/api/orders/{id}/update-status/` | Update order status (owner/staff) |
| POST | `/api/orders/{id}/assign-staff/` | Assign staff to order (owner only) |

Query parameters: `?status=`, `?ordering=`

### Order Status Workflow

Orders follow this status flow:

```
pending -> confirmed -> processing -> shipped -> delivered
    |          |             |
    v          v             v
cancelled  cancelled    cancelled
```

## Authentication

All protected endpoints require a JWT token in the Authorization header:

```
Authorization: Bearer <access_token>
```

Login response includes:

- `access`: Access token (1 hour validity)
- `refresh`: Refresh token (7 days validity)

## Roles

| Role | Permissions |
|------|-------------|
| **owner** | Full access to all tenant data, can manage staff |
| **staff** | Can manage assigned products/orders, view all products |
| **customer** | Can view products, place orders, view own orders |

### Implementation

Custom perms classes are implemented at `core/permissions.py`:

- `IsSameTenant`: Ensures user only accesses their tenants data
- `IsOwnerOrStaffOrRO`: Owner or staff can edit, customers are read-only
- `CanManageOrder`: Controls order access based on role

### Order Assignment

- Orders are auto-assigned to staff using round-robin algo
- Staff with less pending orders gets the next order
- Owners can manually reassign using `/api/orders/{id}/assign-staff/`

## Testing Interface

A simple HTML interface is available at `/test/` for manual testing:

- Login/Register
- View and manage products
- Place and track orders
- Update order status

## API Documentation

Interactive Swagger documentation is available at `/docs/`

## Linting and type checking

`ruff` and `ty` are dev-only tools managed by `uv`; `uv sync` installs them from the
`dev` dependency group. Configuration lives in `pyproject.toml`.

```bash
make lint        # ruff check .
make format      # ruff format .
make typecheck   # ty check
```

The equivalent commands can be run directly with `uv run ruff check .`,
`uv run ruff format .` and `uv run ty check`.
