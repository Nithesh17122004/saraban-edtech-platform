from django.contrib import admin
from .models import AcademicYear, SchoolClass, Section, Subject, Teacher, Student, ClassSubject, StudentEnrollment


@admin.register(AcademicYear)
class AcademicYearAdmin(admin.ModelAdmin):
    list_display = ("name", "institution", "start_date", "end_date", "is_current", "is_active")
    list_filter = ("institution", "is_current", "is_active")
    search_fields = ("name", "institution__name")


@admin.register(SchoolClass)
class SchoolClassAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "institution", "sort_order", "is_active")
    list_filter = ("institution", "is_active")
    search_fields = ("name", "code", "institution__name")


@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    list_display = ("school_class", "name", "institution", "capacity", "is_active")
    list_filter = ("institution", "school_class", "is_active")


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "institution", "is_active")
    list_filter = ("institution", "is_active")
    search_fields = ("name", "code")


admin.site.register(Teacher)
admin.site.register(Student)
admin.site.register(ClassSubject)
admin.site.register(StudentEnrollment)
