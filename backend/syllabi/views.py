from pathlib import Path
from django.http import FileResponse
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from accounts.permissions import HasActiveInstitutionMembership
from accounts.models import Membership
from .models import SyllabusDocument
from .serializers import SyllabusDocumentSerializer


class SyllabusPermission(HasActiveInstitutionMembership):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.membership.role in (Membership.Role.INSTITUTION_ADMIN, Membership.Role.TEACHER)


class SyllabusDocumentViewSet(viewsets.ModelViewSet):
    serializer_class = SyllabusDocumentSerializer
    permission_classes = [SyllabusPermission]

    def get_queryset(self):
        return SyllabusDocument.objects.filter(
            institution=self.request.institution, is_active=True
        ).select_related("institution", "school_class", "subject", "programme", "course", "semester", "uploaded_by")

    def perform_create(self, serializer):
        uploaded = serializer.validated_data["file"]
        serializer.save(
            institution=self.request.institution,
            uploaded_by=self.request.user,
            original_filename=Path(uploaded.name).name[:255],
            file_size=uploaded.size,
        )

    def perform_update(self, serializer):
        uploaded = serializer.validated_data.get("file")
        values = {}
        if uploaded is not None:
            values["original_filename"] = Path(uploaded.name).name[:255]
            values["file_size"] = uploaded.size
        serializer.save(**values)

    @action(detail=True, methods=["get"], url_path="download")
    def download(self, request, pk=None):
        document = self.get_object()
        if not document.file:
            raise NotFound("The syllabus file is unavailable.")
        response = FileResponse(
            document.file.open("rb"),
            content_type="application/pdf",
            as_attachment=True,
            filename=document.original_filename,
        )
        response["X-Content-Type-Options"] = "nosniff"
        return response
