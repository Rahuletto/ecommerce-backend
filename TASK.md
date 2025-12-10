# Multi-Tenant E-Commerce Platform

Problem Statement:
Build a multi-tenant e-commerce backend where multiple vendors (tenants) can host their stores on a shared platform. Each vendor should manage their own products, orders, and customers independently, while sharing the same backend infrastructure.
Requirements:
• Use Django, Django REST Framework (DRF), and JWT authentication.
• Each tenant should have:
o Vendor information (store name, contact, domain/subdomain)
o Products, Orders, and Customers, visible only to that vendor
• Implement role-based access:
o Store Owner can manage all data (products, orders, users)
o Staff can manage only orders and products assigned to them
o Customer can view and place orders
• JWT tokens must include tenant ID and role for authorization.
• APIs required for:
o Authentication (register/login)
o CRUD for Products and Orders
o Order placement and listing (tenant-specific)

Please submit the following:
1.GitHub repository link
2.README file that includes:
• Setup steps (how to install and run the project)
• List of API endpoints
• A short note on how you implemented multi-tenancy and role-based access

Bonus Points: If you deploy the project to any serverless platform like GCP Cloud Run or AWS Fargate and include the live API URL in your README.

Deadline: 11:59 P.M, 06th December 2025.
