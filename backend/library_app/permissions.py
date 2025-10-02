from rest_framework import permissions

class IsAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_staff

class IsOwnerOrAdmin(permissions.BasePermission):
    """
    Allows access if user is owner of the object (instance.user) or admin.
    Used for loans and user profile edits.
    """
    def has_object_permission(self, request, view, obj):
        if request.user and request.user.is_staff:
            return True
        # For User instance
        if hasattr(obj, "user") and obj.user == request.user:
            return True
        if hasattr(obj, "id") and obj == request.user:
            return True
        # For Loan with .user
        try:
            return obj.user == request.user
        except AttributeError:
            return False
