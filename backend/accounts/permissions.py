from rest_framework.permissions import BasePermission
from .models import Membership


class HasActiveInstitutionMembership(BasePermission):
    """Requires an active membership; never trusts an institution ID from the request body."""

    def has_permission(self, request, view):
        institution = getattr(request, "institution", None)
        return bool(
            request.user and request.user.is_authenticated and institution
            and Membership.objects.filter(
                user=request.user, institution=institution, is_active=True,
                institution__is_active=True,
            ).exists()
        )


class IsInstitutionAdmin(HasActiveInstitutionMembership):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return Membership.objects.filter(
            user=request.user, institution=request.institution, is_active=True,
            role=Membership.Role.INSTITUTION_ADMIN,
        ).exists()
