from django.contrib import admin
from django.http import JsonResponse
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from accounts.views import RegisterInstitutionView, LoginView, LogoutView, MeView, InstitutionContextView
from campuses.views import (
    DepartmentViewSet, ProgrammeViewSet, SemesterViewSet, CourseViewSet,
    FacultyViewSet, CampusStudentViewSet, CourseOfferingViewSet, CourseEnrollmentViewSet,
)
from schools.views import (
    AcademicYearViewSet, SchoolClassViewSet, SectionViewSet, SubjectViewSet,
    TeacherViewSet, StudentViewSet, ClassSubjectViewSet, StudentEnrollmentViewSet,
)


def health(request):
    return JsonResponse({"status": "ok", "service": "saraban-edtech-api"})


router = DefaultRouter()
router.register("academic-years", AcademicYearViewSet, basename="academic-year")
router.register("classes", SchoolClassViewSet, basename="school-class")
router.register("sections", SectionViewSet, basename="section")
router.register("subjects", SubjectViewSet, basename="subject")
router.register("teachers", TeacherViewSet, basename="teacher")
router.register("students", StudentViewSet, basename="student")
router.register("class-subjects", ClassSubjectViewSet, basename="class-subject")
router.register("enrollments", StudentEnrollmentViewSet, basename="student-enrollment")
router.register("departments", DepartmentViewSet, basename="department")
router.register("programmes", ProgrammeViewSet, basename="programme")
router.register("semesters", SemesterViewSet, basename="semester")
router.register("courses", CourseViewSet, basename="course")
router.register("faculty", FacultyViewSet, basename="faculty")
router.register("campus-students", CampusStudentViewSet, basename="campus-student")
router.register("course-offerings", CourseOfferingViewSet, basename="course-offering")
router.register("course-enrollments", CourseEnrollmentViewSet, basename="course-enrollment")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health, name="health"),
    path("api/auth/register-institution/", RegisterInstitutionView.as_view(), name="register-institution"),
    path("api/auth/login/", LoginView.as_view(), name="login"),
    path("api/auth/logout/", LogoutView.as_view(), name="logout"),
    path("api/auth/me/", MeView.as_view(), name="me"),
    path("api/auth/institution-context/", InstitutionContextView.as_view(), name="institution-context"),
    path("api/school/", include(router.urls)),
]
