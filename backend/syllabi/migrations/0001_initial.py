import django.db.models.deletion
import syllabi.models
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ("institutions", "0001_initial"),
        ("accounts", "0001_initial"),
        ("schools", "0001_initial"),
        ("campuses", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="SyllabusDocument",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("title", models.CharField(max_length=180)),
                ("description", models.TextField(blank=True)),
                ("target_type", models.CharField(choices=[("school", "School"), ("campus", "College / University")], max_length=12)),
                ("academic_year", models.CharField(max_length=20)),
                ("file", models.FileField(max_length=500, upload_to=syllabi.models.syllabus_upload_path)),
                ("original_filename", models.CharField(max_length=255)),
                ("file_size", models.PositiveBigIntegerField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("is_active", models.BooleanField(default=True)),
                ("course", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="syllabus_documents", to="campuses.course")),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="syllabus_documents", to="institutions.institution")),
                ("programme", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="syllabus_documents", to="campuses.programme")),
                ("school_class", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="syllabus_documents", to="schools.schoolclass")),
                ("semester", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="syllabus_documents", to="campuses.semester")),
                ("subject", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="syllabus_documents", to="schools.subject")),
                ("uploaded_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="uploaded_syllabi", to="accounts.user")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddIndex(
            model_name="syllabusdocument",
            index=models.Index(fields=["institution", "target_type", "academic_year"], name="syllabi_inst_target_year_idx"),
        ),
    ]
