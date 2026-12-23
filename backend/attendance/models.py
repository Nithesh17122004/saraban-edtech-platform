import uuid
from django.db import models
from django.db.models import Q


class AttendanceSession(models.Model):
    class Scope(models.TextChoices):
        SCHOOL = "school", "School"
        CAMPUS = "campus", "Campus"

    class State(models.TextChoices):
        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="attendance_sessions")
    scope = models.CharField(max_length=10, choices=Scope.choices)
    session_date = models.DateField()
    title = models.CharField(max_length=120, blank=True)
    section = models.ForeignKey("schools.Section", on_delete=models.PROTECT, null=True, blank=True, related_name="attendance_sessions")
    course_offering = models.ForeignKey("campuses.CourseOffering", on_delete=models.PROTECT, null=True, blank=True, related_name="attendance_sessions")
    created_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="created_attendance_sessions")
    state = models.CharField(max_length=10, choices=State.choices, default=State.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-session_date", "-created_at"]
        constraints = [
            models.CheckConstraint(condition=(Q(scope="school", section__isnull=False, course_offering__isnull=True) | Q(scope="campus", section__isnull=True, course_offering__isnull=False)), name="attendance_scope_target_match"),
            models.UniqueConstraint(fields=("institution", "session_date", "section"), condition=Q(section__isnull=False), name="uniq_school_attendance_session_day"),
            models.UniqueConstraint(fields=("institution", "session_date", "course_offering"), condition=Q(course_offering__isnull=False), name="uniq_campus_attendance_session_day"),
        ]
        indexes = [models.Index(fields=("institution", "session_date", "scope"), name="attendance_inst_date_idx")]

    def __str__(self):
        return f"{self.scope} attendance · {self.session_date}"


class AttendanceRecord(models.Model):
    class Status(models.TextChoices):
        PRESENT = "present", "Present"
        ABSENT = "absent", "Absent"
        LATE = "late", "Late"
        EXCUSED = "excused", "Excused"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(AttendanceSession, on_delete=models.CASCADE, related_name="records")
    student = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="attendance_records")
    status = models.CharField(max_length=10, choices=Status.choices)
    note = models.CharField(max_length=240, blank=True)
    marked_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="marked_attendance_records")
    marked_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("session", "student"), name="uniq_student_attendance_session")]
        indexes = [models.Index(fields=("student", "status"), name="attendance_student_status_idx")]
