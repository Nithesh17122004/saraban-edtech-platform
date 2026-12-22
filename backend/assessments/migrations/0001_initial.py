import uuid
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ("institutions", "0001_initial"),
        ("question_bank", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name="Assessment",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("scope", models.CharField(choices=[("school", "School"), ("campus", "College / University")], max_length=12)),
                ("title", models.CharField(max_length=200)),
                ("instructions", models.TextField(blank=True)),
                ("duration_minutes", models.PositiveSmallIntegerField(default=30)),
                ("max_attempts", models.PositiveSmallIntegerField(default=1)),
                ("is_published", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_assessments", to=settings.AUTH_USER_MODEL)),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="assessments", to="institutions.institution")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="AssessmentAttempt",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("attempt_number", models.PositiveSmallIntegerField()),
                ("status", models.CharField(choices=[("in_progress", "In progress"), ("submitted", "Submitted")], default="in_progress", max_length=16)),
                ("started_at", models.DateTimeField(auto_now_add=True)),
                ("submitted_at", models.DateTimeField(blank=True, null=True)),
                ("score", models.DecimalField(decimal_places=2, default=0, max_digits=8)),
                ("max_score", models.DecimalField(decimal_places=2, default=0, max_digits=8)),
                ("needs_manual_review", models.BooleanField(default=False)),
                ("assessment", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="attempts", to="assessments.assessment")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="assessment_attempts", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-started_at"]},
        ),
        migrations.CreateModel(
            name="AssessmentQuestion",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("position", models.PositiveSmallIntegerField(default=0)),
                ("marks", models.DecimalField(decimal_places=2, max_digits=6)),
                ("assessment", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="items", to="assessments.assessment")),
                ("question", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="assessment_items", to="question_bank.question")),
            ],
            options={"ordering": ["position", "id"]},
        ),
        migrations.CreateModel(
            name="AttemptAnswer",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("selected_option_ids", models.JSONField(blank=True, default=list)),
                ("answer_text", models.TextField(blank=True)),
                ("awarded_marks", models.DecimalField(decimal_places=2, default=0, max_digits=6)),
                ("is_correct", models.BooleanField(blank=True, null=True)),
                ("attempt", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="answers", to="assessments.assessmentattempt")),
                ("question", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="attempt_answers", to="question_bank.question")),
            ],
        ),
        migrations.AddConstraint(
            model_name="assessmentquestion",
            constraint=models.UniqueConstraint(fields=("assessment", "question"), name="assessment_unique_question"),
        ),
        migrations.AddConstraint(
            model_name="assessmentquestion",
            constraint=models.UniqueConstraint(fields=("assessment", "position"), name="assessment_unique_position"),
        ),
        migrations.AddConstraint(
            model_name="assessmentquestion",
            constraint=models.CheckConstraint(condition=models.Q(("marks__gt", 0)), name="assessment_item_marks_positive"),
        ),
        migrations.AddConstraint(
            model_name="assessmentattempt",
            constraint=models.UniqueConstraint(fields=("assessment", "user", "attempt_number"), name="assessment_unique_attempt_number"),
        ),
        migrations.AddConstraint(
            model_name="attemptanswer",
            constraint=models.UniqueConstraint(fields=("attempt", "question"), name="assessment_unique_attempt_answer"),
        ),
        migrations.AddIndex(
            model_name="assessment",
            index=models.Index(fields=["institution", "is_published"], name="assessment_inst_pub_idx"),
        ),
    ]
