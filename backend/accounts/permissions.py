from rest_framework.permissions import BasePermission
from institutions.models import Institution
from .models import Membership


def resolve_request_institution(request):
    """Resolve tenant from a slug header and verify membership before exposing it."""
    slug = request.headers.get("X-Institution-Slug", "").strip().lower()
    if not slug or not request.user or not request.user.is_authenticated:
        return None
    membership = Membership.objects.select_related("institution").filter(
        user=request.user, institution__slug=slug, is_active=True,
        institution__is_active=True,
    ).first()
    request.institution = membership.institution if membership else None
    request.membership = membership
    return request.institution


class HasActiveInstitutionMembership(BasePermission):
    def has_permission(self, request, view):
        return resolve_request_institution(request) is not None


class IsInstitutionAdmin(HasActiveInstitutionMembership):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return request.membership.role == Membership.Role.INSTITUTION_ADMIN
