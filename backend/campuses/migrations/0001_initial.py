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
            name="Department",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=160)),
                ("code", models.SlugField(max_length=40)),
                ("description", models.TextField(blank=True)),
                ("is_active", models.BooleanField(default=True)),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="institutions.institution")),
            ],
            options={"ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="Course",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("title", models.CharField(max_length=180)),
                ("code", models.SlugField(max_length=50)),
                ("credits", models.DecimalField(decimal_places=1, default=3, max_digits=4)),
                ("description", models.TextField(blank=True)),
                ("is_active", models.BooleanField(default=True)),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="institutions.institution")),
            ],
            options={"ordering": ["code"]},
        ),
        migrations.CreateModel(
            name="Programme",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=180)),
                ("code", models.SlugField(max_length=50)),
                ("award_type", models.CharField(choices=[("certificate", "Certificate"), ("diploma", "Diploma"), ("ug", "Undergraduate"), ("pg", "Postgraduate"), ("doctoral", "Doctoral")], max_length=20)),
                ("duration_semesters", models.PositiveSmallIntegerField(default=6)),
                ("is_active", models.BooleanField(default=True)),
                ("department", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="programmes", to="campuses.department")),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="institutions.institution")),
            ],
            options={"ordering": ["department__name", "name"]},
        ),
        migrations.CreateModel(
            name="Semester",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("number", models.PositiveSmallIntegerField()),
                ("academic_year", models.CharField(max_length=20)),
                ("starts_on", models.DateField(blank=True, null=True)),
                ("ends_on", models.DateField(blank=True, null=True)),
                ("is_current", models.BooleanField(default=False)),
                ("is_active", models.BooleanField(default=True)),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="institutions.institution")),
                ("programme", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="semesters", to="campuses.programme")),
            ],
            options={"ordering": ["programme__name", "academic_year", "number"]},
        ),
        migrations.CreateModel(
            name="Faculty",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("employee_id", models.CharField(max_length=40)),
                ("designation", models.CharField(blank=True, max_length=100)),
                ("joined_on", models.DateField(blank=True, null=True)),
                ("is_active", models.BooleanField(default=True)),
                ("department", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="faculty", to="campuses.department")),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="institutions.institution")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="campus_faculty_profiles", to="accounts.user")),
            ],
        ),
        migrations.CreateModel(
            name="CampusStudent",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("registration_number", models.CharField(max_length=40)),
                ("admission_year", models.PositiveSmallIntegerField()),
                ("is_active", models.BooleanField(default=True)),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="institutions.institution")),
                ("programme", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="students", to="campuses.programme")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="campus_student_profiles", to="accounts.user")),
            ],
        ),
        migrations.CreateModel(
            name="CourseOffering",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("section_code", models.CharField(blank=True, max_length=30)),
                ("capacity", models.PositiveSmallIntegerField(default=60)),
                ("is_active", models.BooleanField(default=True)),
                ("course", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="offerings", to="campuses.course")),
                ("faculty", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="course_offerings", to="campuses.faculty")),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="institutions.institution")),
                ("semester", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="offerings", to="campuses.semester")),
            ],
            options={"ordering": ["semester__academic_year", "semester__number", "course__code"]},
        ),
        migrations.CreateModel(
            name="CourseEnrollment",
            fields=[
                ("id", models.BigAutoField(primary_key=True, serialize=False)),
                ("status", models.CharField(choices=[("enrolled", "Enrolled"), ("completed", "Completed"), ("dropped", "Dropped")], default="enrolled", max_length=16)),
                ("grade", models.CharField(blank=True, max_length=8)),
                ("enrolled_at", models.DateTimeField(auto_now_add=True)),
                ("institution", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="institutions.institution")),
                ("offering", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="enrollments", to="campuses.courseoffering")),
                ("student", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="course_enrollments", to="campuses.campusstudent")),
            ],
        ),
        migrations.AddConstraint("department", models.UniqueConstraint(fields=("institution", "code"), name="uniq_department_code")),
        migrations.AddConstraint("programme", models.UniqueConstraint(fields=("institution", "code"), name="uniq_programme_code")),
        migrations.AddConstraint("semester", models.UniqueConstraint(fields=("institution", "programme", "academic_year", "number"), name="uniq_programme_semester")),
        migrations.AddConstraint("semester", models.UniqueConstraint(condition=models.Q(is_current=True), fields=("institution", "programme", "academic_year"), name="uniq_current_programme_semester")),
        migrations.AddConstraint("course", models.UniqueConstraint(fields=("institution", "code"), name="uniq_course_code")),
        migrations.AddConstraint("faculty", models.UniqueConstraint(fields=("institution", "employee_id"), name="uniq_faculty_employee_id")),
        migrations.AddConstraint("faculty", models.UniqueConstraint(fields=("institution", "user"), name="uniq_faculty_user")),
        migrations.AddConstraint("campusstudent", models.UniqueConstraint(fields=("institution", "registration_number"), name="uniq_campus_registration_no")),
        migrations.AddConstraint("campusstudent", models.UniqueConstraint(fields=("institution", "user"), name="uniq_campus_student_user")),
        migrations.AddConstraint("courseoffering", models.UniqueConstraint(fields=("institution", "course", "semester", "section_code"), name="uniq_course_offering")),
        migrations.AddConstraint("courseenrollment", models.UniqueConstraint(fields=("institution", "student", "offering"), name="uniq_student_course_offering")),
    ]
