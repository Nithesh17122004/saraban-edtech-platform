import uuid
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("assessments", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name="LiveQuizSession",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("join_code", models.CharField(max_length=8, unique=True)),
                ("status", models.CharField(choices=[("waiting", "Waiting"), ("live", "Live"), ("paused", "Paused"), ("ended", "Ended")], default="waiting", max_length=10)),
                ("started_at", models.DateTimeField(blank=True, null=True)),
                ("ends_at", models.DateTimeField(blank=True, null=True)),
                ("ended_at", models.DateTimeField(blank=True, null=True)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("assessment", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="live_sessions", to="assessments.assessment")),
                ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_live_quizzes", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="LiveQuizParticipant",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("score", models.DecimalField(decimal_places=2, default=0, max_digits=8)),
                ("joined_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("session", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="participants", to="assessments.livequizsession")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="live_quiz_participations", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-score", "joined_at"]},
        ),
        migrations.CreateModel(
            name="LiveQuizAnswer",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("selected_option_ids", models.JSONField(blank=True, default=list)),
                ("is_correct", models.BooleanField(default=False)),
                ("awarded_marks", models.DecimalField(decimal_places=2, default=0, max_digits=6)),
                ("answered_at", models.DateTimeField()),
                ("participant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="answers", to="assessments.livequizparticipant")),
                ("question", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="live_quiz_answers", to="question_bank.question")),
            ],
        ),
        migrations.CreateModel(
            name="LiveQuizConnectionTicket",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("token_hash", models.CharField(max_length=64, unique=True)),
                ("expires_at", models.DateTimeField()),
                ("used_at", models.DateTimeField(blank=True, null=True)),
                ("session", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="connection_tickets", to="assessments.livequizsession")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="live_quiz_tickets", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.AddConstraint(model_name="livequizparticipant", constraint=models.UniqueConstraint(fields=("session", "user"), name="livequiz_unique_participant")),
        migrations.AddConstraint(model_name="livequizanswer", constraint=models.UniqueConstraint(fields=("participant", "question"), name="livequiz_unique_answer")),
        migrations.AddIndex(model_name="livequizsession", index=models.Index(fields=["join_code", "status"], name="livequiz_code_status_idx")),
    ]
