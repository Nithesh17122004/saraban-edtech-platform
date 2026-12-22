import uuid
from django.db import models
from django.db.models import Q


class Assessment(models.Model):
    class Scope(models.TextChoices):
        SCHOOL = "school", "School"
        CAMPUS = "campus", "College / University"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="assessments")
    scope = models.CharField(max_length=12, choices=Scope.choices)
    title = models.CharField(max_length=200)
    instructions = models.TextField(blank=True)
    duration_minutes = models.PositiveSmallIntegerField(default=30)
    max_attempts = models.PositiveSmallIntegerField(default=1)
    is_published = models.BooleanField(default=False)
    created_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="created_assessments")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=("institution", "is_published"), name="assessment_inst_pub_idx")]

    def __str__(self):
        return self.title


class AssessmentQuestion(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="items")
    question = models.ForeignKey("question_bank.Question", on_delete=models.PROTECT, related_name="assessment_items")
    position = models.PositiveSmallIntegerField(default=0)
    marks = models.DecimalField(max_digits=6, decimal_places=2)

    class Meta:
        ordering = ["position", "id"]
        constraints = [
            models.UniqueConstraint(fields=("assessment", "question"), name="assessment_unique_question"),
            models.UniqueConstraint(fields=("assessment", "position"), name="assessment_unique_position"),
            models.CheckConstraint(condition=Q(marks__gt=0), name="assessment_item_marks_positive"),
        ]


class AssessmentAttempt(models.Model):
    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress", "In progress"
        SUBMITTED = "submitted", "Submitted"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="attempts")
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="assessment_attempts")
    attempt_number = models.PositiveSmallIntegerField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.IN_PROGRESS)
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    score = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    max_score = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    needs_manual_review = models.BooleanField(default=False)

    class Meta:
        ordering = ["-started_at"]
        constraints = [
            models.UniqueConstraint(fields=("assessment", "user", "attempt_number"), name="assessment_unique_attempt_number"),
        ]


class AttemptAnswer(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    attempt = models.ForeignKey(AssessmentAttempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey("question_bank.Question", on_delete=models.PROTECT, related_name="attempt_answers")
    selected_option_ids = models.JSONField(default=list, blank=True)
    answer_text = models.TextField(blank=True)
    awarded_marks = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    is_correct = models.BooleanField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("attempt", "question"), name="assessment_unique_attempt_answer")]


class LiveQuizSession(models.Model):
    class Status(models.TextChoices):
        WAITING = "waiting", "Waiting"
        LIVE = "live", "Live"
        PAUSED = "paused", "Paused"
        ENDED = "ended", "Ended"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="live_sessions")
    created_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="created_live_quizzes")
    join_code = models.CharField(max_length=8, unique=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.WAITING)
    started_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    remaining_seconds = models.PositiveIntegerField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=("join_code", "status"), name="livequiz_code_status_idx")]


class LiveQuizParticipant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(LiveQuizSession, on_delete=models.CASCADE, related_name="participants")
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="live_quiz_participations")
    score = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    joined_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-score", "joined_at"]
        constraints = [models.UniqueConstraint(fields=("session", "user"), name="livequiz_unique_participant")]


class LiveQuizAnswer(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    participant = models.ForeignKey(LiveQuizParticipant, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey("question_bank.Question", on_delete=models.PROTECT, related_name="live_quiz_answers")
    selected_option_ids = models.JSONField(default=list, blank=True)
    is_correct = models.BooleanField(default=False)
    awarded_marks = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    answered_at = models.DateTimeField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=("participant", "question"), name="livequiz_unique_answer")]


class LiveQuizConnectionTicket(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(LiveQuizSession, on_delete=models.CASCADE, related_name="connection_tickets")
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="live_quiz_tickets")
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
