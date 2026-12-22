from pathlib import Path
from django.http import FileResponse
from django.core.files.storage import default_storage
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from accounts.permissions import HasActiveInstitutionMembership, resolve_request_institution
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
        # Reuse the verified tenant attached by the permission class. Resolve only
        # as a fallback when this method is invoked without that request context.
        membership = getattr(self.request, "membership", None)
        if membership is None:
            resolve_request_institution(self.request)
            membership = getattr(self.request, "membership", None)
        if membership is None or not membership.is_active or not membership.institution.is_active:
            return SyllabusDocument.objects.none()
        institution = membership.institution
        return SyllabusDocument.objects.filter(
            institution=institution, is_active=True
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
        old_file_name = serializer.instance.file.name if uploaded is not None else None
        values = {}
        if uploaded is not None:
            values["original_filename"] = Path(uploaded.name).name[:255]
            values["file_size"] = uploaded.size
        document = serializer.save(**values)
        if old_file_name and old_file_name != document.file.name:
            default_storage.delete(old_file_name)

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=["is_active", "updated_at"])

    @action(detail=True, methods=["get"], url_path="download")
    def download(self, request, pk=None):
        # Resolve the tenant and fetch by the action's explicit primary key.
        # The institution predicate preserves strict tenant isolation.
        membership = getattr(request, "membership", None)
        if membership is None:
            resolve_request_institution(request)
            membership = getattr(request, "membership", None)
        if membership is None or not membership.is_active or not membership.institution.is_active:
            raise NotFound("Institution access could not be resolved.")
        institution = membership.institution
        document = get_object_or_404(
            SyllabusDocument.objects.select_related("institution"),
            pk=pk,
            institution=institution,
            is_active=True,
        )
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
