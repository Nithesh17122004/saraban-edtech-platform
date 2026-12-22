from django.contrib import admin
from .models import SyllabusDocument


@admin.register(SyllabusDocument)
class SyllabusDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "institution", "target_type", "academic_year", "original_filename", "file_size", "uploaded_by", "is_active", "created_at")
    list_filter = ("institution", "target_type", "academic_year", "is_active")
    search_fields = ("title", "original_filename", "institution__name", "uploaded_by__email")
    readonly_fields = ("id", "file_size", "original_filename", "uploaded_by", "created_at", "updated_at")
