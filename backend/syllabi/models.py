import uuid
from pathlib import Path
from django.db import models
from django.core.exceptions import ValidationError


def syllabus_upload_path(instance, filename):
    suffix = Path(filename).suffix.lower() or ".pdf"
    return f"syllabi/{instance.institution_id}/{uuid.uuid4().hex}{suffix}"


class SyllabusDocument(models.Model):
    class TargetType(models.TextChoices):
        SCHOOL = "school", "School"
        CAMPUS = "campus", "College / University"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="syllabus_documents")
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    target_type = models.CharField(max_length=12, choices=TargetType.choices)
    academic_year = models.CharField(max_length=20)
    school_class = models.ForeignKey("schools.SchoolClass", on_delete=models.PROTECT, null=True, blank=True, related_name="syllabus_documents")
    subject = models.ForeignKey("schools.Subject", on_delete=models.PROTECT, null=True, blank=True, related_name="syllabus_documents")
    programme = models.ForeignKey("campuses.Programme", on_delete=models.PROTECT, null=True, blank=True, related_name="syllabus_documents")
    course = models.ForeignKey("campuses.Course", on_delete=models.PROTECT, null=True, blank=True, related_name="syllabus_documents")
    semester = models.ForeignKey("campuses.Semester", on_delete=models.PROTECT, null=True, blank=True, related_name="syllabus_documents")
    file = models.FileField(upload_to=syllabus_upload_path, max_length=500)
    original_filename = models.CharField(max_length=255)
    file_size = models.PositiveBigIntegerField()
    uploaded_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="uploaded_syllabi")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=("institution", "target_type", "academic_year"), name="syllabi_inst_target_year_idx")]

    def clean(self):
        if self.target_type == self.TargetType.SCHOOL:
            if self.institution.institution_type != "school":
                raise ValidationError({"target_type": "School syllabus documents require a school institution."})
            if not self.school_class_id or not self.subject_id or self.programme_id or self.course_id or self.semester_id:
                raise ValidationError("School syllabus documents must map to a class and subject only.")
            for related in (self.school_class, self.subject):
                if related.institution_id != self.institution_id:
                    raise ValidationError("All syllabus mappings must belong to the same institution.")
        elif self.target_type == self.TargetType.CAMPUS:
            if self.institution.institution_type not in ("college", "university"):
                raise ValidationError({"target_type": "Campus syllabus documents require a college or university."})
            if not self.programme_id or not self.course_id or not self.semester_id or self.school_class_id or self.subject_id:
                raise ValidationError("Campus syllabus documents must map to a programme, course and semester only.")
            for related in (self.programme, self.course, self.semester):
                if related.institution_id != self.institution_id:
                    raise ValidationError("All syllabus mappings must belong to the same institution.")

    def __str__(self):
        return f"{self.title} — {self.institution.slug}"
