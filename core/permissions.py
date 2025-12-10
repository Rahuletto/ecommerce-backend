from rest_framework import permissions


class IsOwner(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "owner"


class IsOwnerOrStaff(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ["owner", "staff"]


class IsOwnerOrStaffOrRO(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False

        if request.user.role in ["owner", "staff"]:
            return True
        if request.method in permissions.SAFE_METHODS:
            return True
        return False


class IsSameTenant(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if hasattr(obj, "tenant") or hasattr(obj, "tenant_id"):
            return obj.tenant_id == request.user.tenant_id
        return True
