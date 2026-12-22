# Generated for Phase 6 question bank.
import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ("institutions", "0001_initial"),
        ("schools", "0002_rename_enrollment_index"),
        ("campuses", "0001_initial"),
        ("accounts", "0002_rename_membership_index"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name="Question",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("scope", models.CharField(choices=[("school", "School"), ("campus", "College / University")], max_length=12)),
                ("question_type", models.CharField(choices=[("single_choice", "Single choice"), ("multiple_choice", "Multiple choice"), ("true_false", "True / False"), ("short_answer", "Short answer")], max_length=20)),
                ("prompt", models.TextField()),
                ("explanation", models.TextField(blank=True)),
                ("difficulty", models.CharField(choices=[("easy", "Easy"), ("medium", "Medium"), ("hard", "Hard")], default="medium", max_length=10)),
                ("marks", models.DecimalField(decimal_places=2, default=1, max_digits=6)),
                ("tags", models.JSONField(blank=True, default=list)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("course", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="questions", to="campuses.course")),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_questions", to=settings.AUTH_USER_MODEL)),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="questions", to="institutions.institution")),
                ("subject", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="questions", to="schools.subject")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="QuestionOption",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("text", models.CharField(max_length=1000)),
                ("is_correct", models.BooleanField(default=False)),
                ("position", models.PositiveSmallIntegerField(default=0)),
                ("question", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="options", to="question_bank.question")),
            ],
            options={"ordering": ["position", "id"]},
        ),
        migrations.AddConstraint(
            model_name="questionoption",
            constraint=models.UniqueConstraint(fields=("question", "position"), name="qbank_unique_option_position"),
        ),
        migrations.AddIndex(
            model_name="question",
            index=models.Index(fields=["institution", "scope", "is_active"], name="qbank_inst_scope_active_idx"),
        ),
        migrations.AddIndex(
            model_name="question",
            index=models.Index(fields=["institution", "difficulty"], name="qbank_inst_difficulty_idx"),
        ),
    ]
