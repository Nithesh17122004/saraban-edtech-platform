import uuid
import learning_resources.models
import django.db.models.deletion
from django.db import migrations, models

class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ("institutions", "0001_initial"),
        ("accounts", "0001_initial"),
        ("schools", "0002_rename_enrollment_index"),
        ("campuses", "0001_initial"),
        ("syllabi", "0001_initial"),
    ]
    operations = [
        migrations.CreateModel(
            name="LearningResource",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("scope", models.CharField(choices=[("school", "School"), ("campus", "College / University")], max_length=10)),
                ("title", models.CharField(max_length=180)),
                ("description", models.TextField(blank=True)),
                ("resource_type", models.CharField(choices=[("file", "Uploaded file"), ("link", "External link")], default="file", max_length=10)),
                ("file", models.FileField(blank=True, max_length=500, upload_to=learning_resources.models.resource_upload_path)),
                ("original_filename", models.CharField(blank=True, max_length=255)),
                ("external_url", models.URLField(blank=True, max_length=1000)),
                ("syllabus_unit", models.CharField(blank=True, max_length=160)),
                ("syllabus_topic", models.CharField(blank=True, max_length=180)),
                ("is_published", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("class_subject", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="learning_resources", to="schools.classsubject")),
                ("course_offering", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="learning_resources", to="campuses.courseoffering")),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="learning_resources", to="institutions.institution")),
                ("section", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="learning_resources", to="schools.section")),
                ("syllabus_document", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="learning_resources", to="syllabi.syllabusdocument")),
                ("uploaded_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="uploaded_learning_resources", to="accounts.user")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddIndex(
            model_name="learningresource",
            index=models.Index(fields=["institution", "scope", "is_published"], name="learnres_inst_pub_idx"),
        ),
    ]
