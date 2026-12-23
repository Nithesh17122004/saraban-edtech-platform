import uuid
from pathlib import Path
from django.db import models

def resource_upload_path(instance, filename):
    suffix = Path(filename).suffix.lower()
    return f"learning-resources/{instance.institution_id}/{uuid.uuid4().hex}{suffix}"

class LearningResource(models.Model):
    class Scope(models.TextChoices):
        SCHOOL = "school", "School"
        CAMPUS = "campus", "College / University"
    class ResourceType(models.TextChoices):
        FILE = "file", "Uploaded file"
        LINK = "link", "External link"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="learning_resources")
    scope = models.CharField(max_length=10, choices=Scope.choices)
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    resource_type = models.CharField(max_length=10, choices=ResourceType.choices, default=ResourceType.FILE)
    file = models.FileField(upload_to=resource_upload_path, max_length=500, blank=True)
    original_filename = models.CharField(max_length=255, blank=True)
    external_url = models.URLField(max_length=1000, blank=True)
    section = models.ForeignKey("schools.Section", on_delete=models.PROTECT, null=True, blank=True, related_name="learning_resources")
    class_subject = models.ForeignKey("schools.ClassSubject", on_delete=models.PROTECT, null=True, blank=True, related_name="learning_resources")
    course_offering = models.ForeignKey("campuses.CourseOffering", on_delete=models.PROTECT, null=True, blank=True, related_name="learning_resources")
    syllabus_document = models.ForeignKey("syllabi.SyllabusDocument", on_delete=models.PROTECT, null=True, blank=True, related_name="learning_resources")
    syllabus_unit = models.CharField(max_length=160, blank=True)
    syllabus_topic = models.CharField(max_length=180, blank=True)
    is_published = models.BooleanField(default=True)
    uploaded_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="uploaded_learning_resources")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=("institution", "scope", "is_published"), name="learnres_inst_pub_idx"),
        ]

    def __str__(self):
        return self.title
