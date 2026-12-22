from django.contrib import admin
from .models import Question, QuestionOption


class QuestionOptionInline(admin.TabularInline):
    model = QuestionOption
    extra = 0


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("prompt", "institution", "scope", "question_type", "difficulty", "marks", "is_active")
    list_filter = ("scope", "question_type", "difficulty", "is_active")
    search_fields = ("prompt", "institution__name")
    inlines = (QuestionOptionInline,)
