import uuid
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [("institutions", "0001_initial"), ("accounts", "0001_initial"), ("schools", "0002_rename_enrollment_index"), ("campuses", "0001_initial")]
    operations = [
        migrations.CreateModel(name="AttendanceSession", fields=[
            ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
            ("scope", models.CharField(choices=[("school", "School"), ("campus", "Campus")], max_length=10)),
            ("session_date", models.DateField()), ("title", models.CharField(blank=True, max_length=120)),
            ("state", models.CharField(choices=[("open", "Open"), ("closed", "Closed")], default="open", max_length=10)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("course_offering", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="attendance_sessions", to="campuses.courseoffering")),
            ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_attendance_sessions", to="accounts.user")),
            ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="attendance_sessions", to="institutions.institution")),
            ("section", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="attendance_sessions", to="schools.section")),
        ], options={"ordering": ["-session_date", "-created_at"]}),
        migrations.CreateModel(name="AttendanceRecord", fields=[
            ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
            ("status", models.CharField(choices=[("present", "Present"), ("absent", "Absent"), ("late", "Late"), ("excused", "Excused")], max_length=10)),
            ("note", models.CharField(blank=True, max_length=240)), ("marked_at", models.DateTimeField(auto_now=True)),
            ("marked_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="marked_attendance_records", to="accounts.user")),
            ("session", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="records", to="attendance.attendancesession")),
            ("student", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="attendance_records", to="accounts.user")),
        ]),
        migrations.AddConstraint(model_name="attendancesession", constraint=models.CheckConstraint(condition=models.Q(models.Q(("scope", "school"), ("section__isnull", False), ("course_offering__isnull", True)), models.Q(("scope", "campus"), ("section__isnull", True), ("course_offering__isnull", False)), _connector="OR"), name="attendance_scope_target_match")),
        migrations.AddConstraint(model_name="attendancesession", constraint=models.UniqueConstraint(condition=models.Q(("section__isnull", False)), fields=("institution", "session_date", "section"), name="uniq_school_attendance_session_day")),
        migrations.AddConstraint(model_name="attendancesession", constraint=models.UniqueConstraint(condition=models.Q(("course_offering__isnull", False)), fields=("institution", "session_date", "course_offering"), name="uniq_campus_attendance_session_day")),
        migrations.AddIndex(model_name="attendancesession", index=models.Index(fields=["institution", "session_date", "scope"], name="attendance_inst_date_idx")),
        migrations.AddConstraint(model_name="attendancerecord", constraint=models.UniqueConstraint(fields=("session", "student"), name="uniq_student_attendance_session")),
        migrations.AddIndex(model_name="attendancerecord", index=models.Index(fields=["student", "status"], name="attendance_student_status_idx")),
    ]
