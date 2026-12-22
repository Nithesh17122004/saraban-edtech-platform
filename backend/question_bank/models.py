import uuid
from django.core.exceptions import ValidationError
from django.db import models


class Question(models.Model):
    class Scope(models.TextChoices):
        SCHOOL = "school", "School"
        CAMPUS = "campus", "College / University"

    class Type(models.TextChoices):
        SINGLE_CHOICE = "single_choice", "Single choice"
        MULTIPLE_CHOICE = "multiple_choice", "Multiple choice"
        TRUE_FALSE = "true_false", "True / False"
        SHORT_ANSWER = "short_answer", "Short answer"

    class Difficulty(models.TextChoices):
        EASY = "easy", "Easy"
        MEDIUM = "medium", "Medium"
        HARD = "hard", "Hard"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="questions")
    scope = models.CharField(max_length=12, choices=Scope.choices)
    question_type = models.CharField(max_length=20, choices=Type.choices)
    prompt = models.TextField()
    explanation = models.TextField(blank=True)
    subject = models.ForeignKey("schools.Subject", null=True, blank=True, on_delete=models.PROTECT, related_name="questions")
    course = models.ForeignKey("campuses.Course", null=True, blank=True, on_delete=models.PROTECT, related_name="questions")
    difficulty = models.CharField(max_length=10, choices=Difficulty.choices, default=Difficulty.MEDIUM)
    marks = models.DecimalField(max_digits=6, decimal_places=2, default=1)
    tags = models.JSONField(default=list, blank=True)
    created_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="created_questions")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=("institution", "scope", "is_active"), name="qbank_inst_scope_active_idx"),
            models.Index(fields=("institution", "difficulty"), name="qbank_inst_difficulty_idx"),
        ]

    def clean(self):
        if self.scope == self.Scope.SCHOOL:
            if not self.subject_id or self.course_id:
                raise ValidationError("School questions require a subject and cannot reference a campus course.")
            if self.subject.institution_id != self.institution_id:
                raise ValidationError({"subject": "Subject must belong to this institution."})
            if self.institution.institution_type != "school":
                raise ValidationError("School questions require a school institution.")
        elif self.scope == self.Scope.CAMPUS:
            if not self.course_id or self.subject_id:
                raise ValidationError("Campus questions require a course and cannot reference a school subject.")
            if self.course.institution_id != self.institution_id:
                raise ValidationError({"course": "Course must belong to this institution."})
            if self.institution.institution_type not in ("college", "university"):
                raise ValidationError("Campus questions require a college or university institution.")
        if self.marks <= 0:
            raise ValidationError({"marks": "Marks must be greater than zero."})

    def __str__(self):
        return self.prompt[:80]


class QuestionOption(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="options")
    text = models.CharField(max_length=1000)
    is_correct = models.BooleanField(default=False)
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]
        constraints = [
            models.UniqueConstraint(fields=("question", "position"), name="qbank_unique_option_position"),
        ]

    def __str__(self):
        return self.text[:80]
