from rest_framework.permissions import BasePermission, SAFE_METHODS

STAFF_GROUP = "BizPulse Staff"


def role_for(user):
    if not user.is_authenticated or not user.is_active:
        return None
    if user.is_superuser:
        return "owner"
    if user.groups.filter(name=STAFF_GROUP).exists():
        return "staff"
    return None


class InventoryPermission(BasePermission):
    def has_permission(self, request, view):
        role = role_for(request.user)
        return role == "owner" or (role == "staff" and request.method in SAFE_METHODS)


class CustomerPermission(BasePermission):
    def has_permission(self, request, view):
        role = role_for(request.user)
        return role == "owner" or (
            role == "staff" and request.method in ("GET", "HEAD", "OPTIONS", "POST", "PUT", "PATCH")
        )


class OrderPermission(BasePermission):
    def has_permission(self, request, view):
        role = role_for(request.user)
        return role == "owner" or (
            role == "staff" and (request.method in SAFE_METHODS or getattr(view, "action", "") == "create")
        )


class OwnerOnly(BasePermission):
    def has_permission(self, request, view):
        return role_for(request.user) == "owner"

