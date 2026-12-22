from rest_framework import permissions, viewsets
from accounts.permissions import HasActiveInstitutionMembership
from accounts.models import Membership
from .models import AcademicYear, SchoolClass, Section, Subject, Teacher, Student, ClassSubject, StudentEnrollment
from .serializers import (
    AcademicYearSerializer, SchoolClassSerializer, SectionSerializer, SubjectSerializer,
    TeacherSerializer, StudentSerializer, ClassSubjectSerializer, StudentEnrollmentSerializer,
)


class SchoolManagementPermission(HasActiveInstitutionMembership):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if request.institution.institution_type != "school":
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.membership.role in (Membership.Role.INSTITUTION_ADMIN, Membership.Role.TEACHER)


class TenantModelViewSet(viewsets.ModelViewSet):
    permission_classes = [SchoolManagementPermission]

    def get_queryset(self):
        return self.queryset.filter(institution=self.request.institution)

    def perform_create(self, serializer):
        serializer.save(institution=self.request.institution)


class AcademicYearViewSet(TenantModelViewSet):
    queryset = AcademicYear.objects.all()
    serializer_class = AcademicYearSerializer


class SchoolClassViewSet(TenantModelViewSet):
    queryset = SchoolClass.objects.all()
    serializer_class = SchoolClassSerializer


class SectionViewSet(TenantModelViewSet):
    queryset = Section.objects.select_related("school_class").all()
    serializer_class = SectionSerializer


class SubjectViewSet(TenantModelViewSet):
    queryset = Subject.objects.all()
    serializer_class = SubjectSerializer


class TeacherViewSet(TenantModelViewSet):
    queryset = Teacher.objects.select_related("user").all()
    serializer_class = TeacherSerializer


class StudentViewSet(TenantModelViewSet):
    queryset = Student.objects.select_related("user").all()
    serializer_class = StudentSerializer


class ClassSubjectViewSet(TenantModelViewSet):
    queryset = ClassSubject.objects.select_related("school_class", "subject", "teacher").all()
    serializer_class = ClassSubjectSerializer


class StudentEnrollmentViewSet(TenantModelViewSet):
    queryset = StudentEnrollment.objects.select_related("student__user", "academic_year", "section__school_class").all()
    serializer_class = StudentEnrollmentSerializer
