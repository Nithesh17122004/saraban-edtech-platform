import uuid
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ("institutions", "0001_initial"),
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="AcademicYear",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=40)),
                ("start_date", models.DateField()),
                ("end_date", models.DateField()),
                ("is_current", models.BooleanField(default=False)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="institutions.institution")),
            ],
            options={"ordering": ["-start_date"]},
        ),
        migrations.CreateModel(
            name="SchoolClass",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=80)),
                ("code", models.SlugField(max_length=40)),
                ("sort_order", models.PositiveSmallIntegerField(default=0)),
                ("is_active", models.BooleanField(default=True)),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="institutions.institution")),
            ],
            options={"ordering": ["sort_order", "name"]},
        ),
        migrations.CreateModel(
            name="Subject",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=100)),
                ("code", models.SlugField(max_length=40)),
                ("description", models.TextField(blank=True)),
                ("is_active", models.BooleanField(default=True)),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="institutions.institution")),
            ],
            options={"ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="Teacher",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("employee_code", models.CharField(max_length=40)),
                ("phone", models.CharField(blank=True, max_length=25)),
                ("joined_on", models.DateField(blank=True, null=True)),
                ("is_active", models.BooleanField(default=True)),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="institutions.institution")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="school_teacher_profiles", to="accounts.user")),
            ],
        ),
        migrations.CreateModel(
            name="Student",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("admission_number", models.CharField(max_length=40)),
                ("date_of_birth", models.DateField(blank=True, null=True)),
                ("guardian_name", models.CharField(blank=True, max_length=150)),
                ("guardian_phone", models.CharField(blank=True, max_length=25)),
                ("admitted_on", models.DateField(blank=True, null=True)),
                ("is_active", models.BooleanField(default=True)),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="institutions.institution")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="school_student_profiles", to="accounts.user")),
            ],
        ),
        migrations.CreateModel(
            name="Section",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=40)),
                ("capacity", models.PositiveSmallIntegerField(default=40)),
                ("room", models.CharField(blank=True, max_length=40)),
                ("is_active", models.BooleanField(default=True)),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="institutions.institution")),
                ("school_class", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="sections", to="schools.schoolclass")),
            ],
            options={"ordering": ["school_class__sort_order", "name"]},
        ),
        migrations.CreateModel(
            name="ClassSubject",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="institutions.institution")),
                ("school_class", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="class_subjects", to="schools.schoolclass")),
                ("subject", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="class_subjects", to="schools.subject")),
                ("teacher", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="teaching_assignments", to="schools.teacher")),
            ],
            options={"ordering": ["school_class__sort_order", "subject__name"]},
        ),
        migrations.CreateModel(
            name="StudentEnrollment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("roll_number", models.CharField(max_length=30)),
                ("status", models.CharField(choices=[("active", "Active"), ("completed", "Completed"), ("withdrawn", "Withdrawn")], default="active", max_length=16)),
                ("enrolled_at", models.DateTimeField(auto_now_add=True)),
                ("academic_year", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="enrollments", to="schools.academicyear")),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="institutions.institution")),
                ("section", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="enrollments", to="schools.section")),
                ("student", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="enrollments", to="schools.student")),
            ],
        ),
        migrations.AddConstraint("academicyear", models.UniqueConstraint(fields=("institution", "name"), name="uniq_school_year_name")),
        migrations.AddConstraint("academicyear", models.UniqueConstraint(condition=models.Q(is_current=True), fields=("institution",), name="uniq_current_school_year")),
        migrations.AddConstraint("schoolclass", models.UniqueConstraint(fields=("institution", "code"), name="uniq_school_class_code")),
        migrations.AddConstraint("subject", models.UniqueConstraint(fields=("institution", "code"), name="uniq_school_subject_code")),
        migrations.AddConstraint("teacher", models.UniqueConstraint(fields=("institution", "employee_code"), name="uniq_teacher_employee_code")),
        migrations.AddConstraint("teacher", models.UniqueConstraint(fields=("institution", "user"), name="uniq_teacher_user")),
        migrations.AddConstraint("student", models.UniqueConstraint(fields=("institution", "admission_number"), name="uniq_student_admission_no")),
        migrations.AddConstraint("student", models.UniqueConstraint(fields=("institution", "user"), name="uniq_student_user")),
        migrations.AddConstraint("section", models.UniqueConstraint(fields=("institution", "school_class", "name"), name="uniq_section_per_class")),
        migrations.AddConstraint("classsubject", models.UniqueConstraint(fields=("institution", "school_class", "subject"), name="uniq_class_subject")),
        migrations.AddConstraint("studentenrollment", models.UniqueConstraint(fields=("institution", "academic_year", "student"), name="uniq_student_year_enrollment")),
        migrations.AddConstraint("studentenrollment", models.UniqueConstraint(fields=("institution", "academic_year", "section", "roll_number"), name="uniq_roll_per_section_year")),
        migrations.AddIndex("studentenrollment", models.Index(fields=["institution", "academic_year", "section", "status"], name="schools_st_institu_4c0e1a_idx")),
    ]
