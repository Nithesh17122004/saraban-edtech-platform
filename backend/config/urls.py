from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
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
from syllabi.views import SyllabusDocumentViewSet
from question_bank.views import QuestionViewSet
from assessments.views import AssessmentViewSet, AssessmentAttemptViewSet, LiveQuizSessionViewSet
from attendance.views import AttendanceSessionViewSet, MyAttendanceView
from coursework.views import AssignmentViewSet, SubmissionViewSet
from learning_resources.views import LearningResourceViewSet


def health(request):
    return JsonResponse({"status": "ok", "service": "saraban-edtech-api"})


school_router = DefaultRouter()
school_router.register("academic-years", AcademicYearViewSet, basename="academic-year")
school_router.register("classes", SchoolClassViewSet, basename="school-class")
school_router.register("sections", SectionViewSet, basename="section")
school_router.register("subjects", SubjectViewSet, basename="subject")
school_router.register("teachers", TeacherViewSet, basename="teacher")
school_router.register("students", StudentViewSet, basename="student")
school_router.register("class-subjects", ClassSubjectViewSet, basename="class-subject")
school_router.register("enrollments", StudentEnrollmentViewSet, basename="student-enrollment")

campus_router = DefaultRouter()
campus_router.register("departments", DepartmentViewSet, basename="department")
campus_router.register("programmes", ProgrammeViewSet, basename="programme")
campus_router.register("semesters", SemesterViewSet, basename="semester")
campus_router.register("courses", CourseViewSet, basename="course")
campus_router.register("faculty", FacultyViewSet, basename="faculty")
campus_router.register("students", CampusStudentViewSet, basename="campus-student")
campus_router.register("course-offerings", CourseOfferingViewSet, basename="course-offering")
campus_router.register("course-enrollments", CourseEnrollmentViewSet, basename="course-enrollment")

syllabus_router = DefaultRouter()
syllabus_router.register("documents", SyllabusDocumentViewSet, basename="syllabus-document")

question_router = DefaultRouter()
question_router.register("questions", QuestionViewSet, basename="question")

learning_resource_router = DefaultRouter()
learning_resource_router.register("learning-resources", LearningResourceViewSet, basename="learning-resource")

coursework_router = DefaultRouter()
coursework_router.register("assignments", AssignmentViewSet, basename="coursework-assignment")
coursework_router.register("submissions", SubmissionViewSet, basename="coursework-submission")

attendance_router = DefaultRouter()
attendance_router.register("sessions", AttendanceSessionViewSet, basename="attendance-session")

assessment_router = DefaultRouter()
assessment_router.register("assessments", AssessmentViewSet, basename="assessment")
assessment_router.register("assessment-attempts", AssessmentAttemptViewSet, basename="assessment-attempt")
assessment_router.register("live-sessions", LiveQuizSessionViewSet, basename="live-session")

urlpatterns = [
    path("", health, name="root-health"),
    path("admin/", admin.site.urls),
    path("api/health/", health, name="health"),
    path("api/auth/register-institution/", RegisterInstitutionView.as_view(), name="register-institution"),
    path("api/auth/login/", LoginView.as_view(), name="login"),
    path("api/auth/logout/", LogoutView.as_view(), name="logout"),
    path("api/auth/me/", MeView.as_view(), name="me"),
    path("api/auth/institution-context/", InstitutionContextView.as_view(), name="institution-context"),
    path("api/school/", include(school_router.urls)),
    path("api/campus/", include(campus_router.urls)),
    path("api/syllabi/", include(syllabus_router.urls)),
    path("api/question-bank/", include(question_router.urls)),
    path("api/", include(assessment_router.urls)),
    path("api/attendance/", include(attendance_router.urls)),
    path("api/coursework/", include(coursework_router.urls)),
    path("api/", include(learning_resource_router.urls)),
    path("api/attendance/my-summary/", MyAttendanceView.as_view(), name="my-attendance-summary"),
]
