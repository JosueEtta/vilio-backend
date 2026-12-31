from rest_framework.permissions import BasePermission


class IsVilioAdmin(BasePermission):
    """Allow only authenticated Vilio application administrators."""

    message = "Only Vilio administrators can manage categories."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_superuser
        )
