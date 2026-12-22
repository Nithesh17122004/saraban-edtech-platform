from django.contrib import admin
from .models import Department, Programme, Semester, Course, Faculty, CampusStudent, CourseOffering, CourseEnrollment


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "institution", "is_active")
    list_filter = ("institution", "is_active")
    search_fields = ("name", "code")


@admin.register(Programme)
class ProgrammeAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "department", "award_type", "duration_semesters", "institution")
    list_filter = ("institution", "award_type", "department")
    search_fields = ("name", "code")


@admin.register(Semester)
class SemesterAdmin(admin.ModelAdmin):
    list_display = ("programme", "number", "academic_year", "is_current", "institution")
    list_filter = ("institution", "academic_year", "is_current")


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("code", "title", "credits", "institution", "is_active")
    list_filter = ("institution", "is_active")
    search_fields = ("code", "title")


@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    list_display = ("user", "employee_id", "department", "designation", "institution", "is_active")
    list_filter = ("institution", "department", "is_active")
    search_fields = ("user__email", "employee_id")


@admin.register(CampusStudent)
class CampusStudentAdmin(admin.ModelAdmin):
    list_display = ("registration_number", "user", "programme", "admission_year", "institution", "is_active")
    list_filter = ("institution", "programme", "admission_year", "is_active")
    search_fields = ("registration_number", "user__email")


admin.site.register(CourseOffering)
admin.site.register(CourseEnrollment)
