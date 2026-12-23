from pathlib import Path
from django.db.models import Q
from django.http import FileResponse
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from accounts.models import Membership
from accounts.permissions import HasActiveInstitutionMembership
from schools.models import StudentEnrollment
from campuses.models import CourseEnrollment
from .models import LearningResource
from .serializers import LearningResourceSerializer

STAFF = (Membership.Role.INSTITUTION_ADMIN, Membership.Role.TEACHER)

class LearningResourceViewSet(viewsets.ModelViewSet):
    serializer_class = LearningResourceSerializer
    permission_classes = [HasActiveInstitutionMembership]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        qs = LearningResource.objects.filter(institution=self.request.institution).select_related(
            "section__school_class", "class_subject__subject", "course_offering__course",
            "syllabus_document", "uploaded_by",
        )
        role = self.request.membership.role
        if role == Membership.Role.STUDENT:
            qs = qs.filter(is_published=True).filter(
                Q(scope="school", section__enrollments__student__user=self.request.user,
                  section__enrollments__academic_year__is_current=True, section__enrollments__status="active")
                | Q(scope="campus", course_offering__enrollments__student__user=self.request.user,
                    course_offering__enrollments__status="enrolled")
            ).distinct()
        elif role == Membership.Role.TEACHER:
            qs = qs.filter(
                Q(scope="school", class_subject__teacher__user=self.request.user)
                | Q(scope="campus", course_offering__faculty__user=self.request.user)
                | Q(uploaded_by=self.request.user)
            ).distinct()
        return qs

    def perform_create(self, serializer):
        if self.request.membership.role not in STAFF:
            raise PermissionDenied("Only faculty/teachers or institution administrators can publish learning resources.")
        upload = serializer.validated_data.get("file")
        serializer.save(
            institution=self.request.institution,
            uploaded_by=self.request.user,
            original_filename=Path(upload.name).name[:255] if upload else "",
        )

    def perform_update(self, serializer):
        if self.request.membership.role not in STAFF:
            raise PermissionDenied("Only faculty/teachers can update learning resources.")
        item = self.get_object()
        if self.request.membership.role == Membership.Role.TEACHER and item.uploaded_by_id != self.request.user.id:
            raise PermissionDenied("You can edit only resources you uploaded.")
        upload = serializer.validated_data.get("file")
        serializer.save(original_filename=Path(upload.name).name[:255] if upload else item.original_filename)

    def perform_destroy(self, instance):
        if self.request.membership.role not in STAFF:
            raise PermissionDenied("Only faculty/teachers can remove learning resources.")
        if self.request.membership.role == Membership.Role.TEACHER and instance.uploaded_by_id != self.request.user.id:
            raise PermissionDenied("You can remove only resources you uploaded.")
        if instance.file:
            instance.file.delete(save=False)
        instance.delete()

    @action(detail=True, methods=["get"], url_path="download")
    def download(self, request, pk=None):
        item = self.get_object()
        if item.resource_type != "file" or not item.file:
            raise ValidationError("This resource is an external link, not an uploaded file.")
        return FileResponse(
            item.file.open("rb"),
            as_attachment=True,
            filename=item.original_filename or Path(item.file.name).name,
        )
