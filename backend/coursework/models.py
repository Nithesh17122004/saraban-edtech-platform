import uuid
from pathlib import Path
from django.db import models
ALLOWED_SUBMISSION_EXTENSIONS = {".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx", ".zip", ".txt", ".jpg", ".jpeg", ".png"}
def assignment_attachment_path(instance, filename): return f"coursework/{instance.institution_id}/assignments/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"
def student_submission_path(instance, filename): return f"coursework/{instance.assignment.institution_id}/submissions/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"
class Assignment(models.Model):
    class Scope(models.TextChoices):
        SCHOOL = "school", "School"
        CAMPUS = "campus", "College / University"
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="coursework_assignments")
    scope = models.CharField(max_length=10, choices=Scope.choices)
    title = models.CharField(max_length=180)
    instructions = models.TextField()
    syllabus_document = models.ForeignKey("syllabi.SyllabusDocument", on_delete=models.PROTECT, related_name="coursework_assignments")
    syllabus_unit = models.CharField(max_length=160)
    syllabus_topic = models.CharField(max_length=180)
    section = models.ForeignKey("schools.Section", on_delete=models.PROTECT, null=True, blank=True, related_name="coursework_assignments")
    class_subject = models.ForeignKey("schools.ClassSubject", on_delete=models.PROTECT, null=True, blank=True, related_name="coursework_assignments")
    course_offering = models.ForeignKey("campuses.CourseOffering", on_delete=models.PROTECT, null=True, blank=True, related_name="coursework_assignments")
    attachment = models.FileField(upload_to=assignment_attachment_path, max_length=500, blank=True)
    attachment_name = models.CharField(max_length=255, blank=True)
    due_at = models.DateTimeField()
    allow_late_submissions = models.BooleanField(default=False)
    max_marks = models.DecimalField(max_digits=7, decimal_places=2, default=100)
    created_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="created_coursework_assignments")
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["due_at", "-created_at"]
        indexes = [models.Index(fields=("institution", "scope", "due_at"), name="coursework_inst_due_idx")]
class AssignmentSubmission(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        GRADED = "graded", "Graded"
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submissions")
    student = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="coursework_submissions")
    file = models.FileField(upload_to=student_submission_path, max_length=500)
    original_filename = models.CharField(max_length=255)
    file_size = models.PositiveBigIntegerField()
    submitted_at = models.DateTimeField(auto_now_add=True)
    is_late = models.BooleanField(default=False)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.SUBMITTED)
    marks_awarded = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    feedback = models.TextField(blank=True)
    graded_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT, null=True, blank=True, related_name="graded_coursework_submissions")
    graded_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        ordering = ["-submitted_at"]
        constraints = [models.UniqueConstraint(fields=("assignment", "student"), name="uniq_assignment_student_submission")]
        indexes = [models.Index(fields=("assignment", "status"), name="coursework_sub_status_idx")]
