from rest_framework import permissions, viewsets
from accounts.models import Membership
from accounts.permissions import HasActiveInstitutionMembership
from .models import Question
from .serializers import QuestionSerializer


class QuestionBankPermission(HasActiveInstitutionMembership):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.membership.role in (Membership.Role.INSTITUTION_ADMIN, Membership.Role.TEACHER)


class QuestionViewSet(viewsets.ModelViewSet):
    serializer_class = QuestionSerializer
    permission_classes = [QuestionBankPermission]

    def get_queryset(self):
        return Question.objects.filter(
            institution=self.request.institution, is_active=True
        ).select_related("institution", "subject", "course", "created_by").prefetch_related("options")

    def perform_create(self, serializer):
        serializer.save(institution=self.request.institution, created_by=self.request.user)

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=("is_active", "updated_at"))
