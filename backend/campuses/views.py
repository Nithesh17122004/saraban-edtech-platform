from rest_framework import permissions, viewsets
from accounts.permissions import HasActiveInstitutionMembership
from accounts.models import Membership
from .models import Department, Programme, Semester, Course, Faculty, CampusStudent, CourseOffering, CourseEnrollment
from .serializers import (
    DepartmentSerializer, ProgrammeSerializer, SemesterSerializer, CourseSerializer,
    FacultySerializer, CampusStudentSerializer, CourseOfferingSerializer, CourseEnrollmentSerializer,
)


class CampusManagementPermission(HasActiveInstitutionMembership):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if request.institution.institution_type not in ("college", "university"):
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.membership.role in (Membership.Role.INSTITUTION_ADMIN, Membership.Role.TEACHER)


class TenantModelViewSet(viewsets.ModelViewSet):
    permission_classes = [CampusManagementPermission]

    def get_queryset(self):
        return self.queryset.filter(institution=self.request.institution)

    def perform_create(self, serializer):
        serializer.save(institution=self.request.institution)


class DepartmentViewSet(TenantModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer


class ProgrammeViewSet(TenantModelViewSet):
    queryset = Programme.objects.select_related("department").all()
    serializer_class = ProgrammeSerializer


class SemesterViewSet(TenantModelViewSet):
    queryset = Semester.objects.select_related("programme").all()
    serializer_class = SemesterSerializer


class CourseViewSet(TenantModelViewSet):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer


class FacultyViewSet(TenantModelViewSet):
    queryset = Faculty.objects.select_related("user", "department").all()
    serializer_class = FacultySerializer


class CampusStudentViewSet(TenantModelViewSet):
    queryset = CampusStudent.objects.select_related("user", "programme").all()
    serializer_class = CampusStudentSerializer


class CourseOfferingViewSet(TenantModelViewSet):
    queryset = CourseOffering.objects.select_related("course", "semester", "faculty").all()
    serializer_class = CourseOfferingSerializer


class CourseEnrollmentViewSet(TenantModelViewSet):
    queryset = CourseEnrollment.objects.select_related("student__user", "offering__course").all()
    serializer_class = CourseEnrollmentSerializer
