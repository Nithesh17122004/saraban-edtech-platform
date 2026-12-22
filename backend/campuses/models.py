import uuid
from django.db import models
from django.core.exceptions import ValidationError


class CampusOwnedModel(models.Model):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE)

    class Meta:
        abstract = True


class Department(CampusOwnedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=160)
    code = models.SlugField(max_length=40)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=("institution", "code"), name="uniq_department_code")]

    def __str__(self):
        return f"{self.name} ({self.code})"


class Programme(CampusOwnedModel):
    class AwardType(models.TextChoices):
        CERTIFICATE = "certificate", "Certificate"
        DIPLOMA = "diploma", "Diploma"
        UG = "ug", "Undergraduate"
        PG = "pg", "Postgraduate"
        DOCTORAL = "doctoral", "Doctoral"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="programmes")
    name = models.CharField(max_length=180)
    code = models.SlugField(max_length=50)
    award_type = models.CharField(max_length=20, choices=AwardType.choices)
    duration_semesters = models.PositiveSmallIntegerField(default=6)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["department__name", "name"]
        constraints = [models.UniqueConstraint(fields=("institution", "code"), name="uniq_programme_code")]

    def clean(self):
        if self.department_id and self.institution_id and self.department.institution_id != self.institution_id:
            raise ValidationError({"department": "Department must belong to the same institution."})

    def __str__(self):
        return f"{self.name} ({self.code})"


class Semester(CampusOwnedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    programme = models.ForeignKey(Programme, on_delete=models.PROTECT, related_name="semesters")
    number = models.PositiveSmallIntegerField()
    academic_year = models.CharField(max_length=20)
    starts_on = models.DateField(null=True, blank=True)
    ends_on = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["programme__name", "academic_year", "number"]
        constraints = [
            models.UniqueConstraint(fields=("institution", "programme", "academic_year", "number"), name="uniq_programme_semester"),
            models.UniqueConstraint(fields=("institution", "programme", "academic_year"), condition=models.Q(is_current=True), name="uniq_current_programme_semester"),
        ]

    def clean(self):
        if self.programme_id and self.institution_id and self.programme.institution_id != self.institution_id:
            raise ValidationError({"programme": "Programme must belong to the same institution."})
        if self.starts_on and self.ends_on and self.ends_on <= self.starts_on:
            raise ValidationError({"ends_on": "Semester end date must be after its start date."})

    def __str__(self):
        return f"{self.programme.code} · Semester {self.number} · {self.academic_year}"


class Course(CampusOwnedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=180)
    code = models.SlugField(max_length=50)
    credits = models.DecimalField(max_digits=4, decimal_places=1, default=3)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["code"]
        constraints = [models.UniqueConstraint(fields=("institution", "code"), name="uniq_course_code")]

    def __str__(self):
        return f"{self.code} — {self.title}"


class Faculty(CampusOwnedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="campus_faculty_profiles")
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="faculty")
    employee_id = models.CharField(max_length=40)
    designation = models.CharField(max_length=100, blank=True)
    joined_on = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("institution", "employee_id"), name="uniq_faculty_employee_id"),
            models.UniqueConstraint(fields=("institution", "user"), name="uniq_faculty_user"),
        ]

    def clean(self):
        from accounts.models import Membership
        if self.department_id and self.institution_id and self.department.institution_id != self.institution_id:
            raise ValidationError({"department": "Department must belong to the same institution."})
        if self.user_id and self.institution_id and not Membership.objects.filter(
            user_id=self.user_id, institution_id=self.institution_id,
            role=Membership.Role.TEACHER, is_active=True
        ).exists():
            raise ValidationError({"user": "User must have an active faculty/teacher membership in this institution."})

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.email} ({self.employee_id})"


class CampusStudent(CampusOwnedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="campus_student_profiles")
    programme = models.ForeignKey(Programme, on_delete=models.PROTECT, related_name="students")
    registration_number = models.CharField(max_length=40)
    admission_year = models.PositiveSmallIntegerField()
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("institution", "registration_number"), name="uniq_campus_registration_no"),
            models.UniqueConstraint(fields=("institution", "user"), name="uniq_campus_student_user"),
        ]

    def clean(self):
        from accounts.models import Membership
        if self.programme_id and self.institution_id and self.programme.institution_id != self.institution_id:
            raise ValidationError({"programme": "Programme must belong to the same institution."})
        if self.user_id and self.institution_id and not Membership.objects.filter(
            user_id=self.user_id, institution_id=self.institution_id,
            role=Membership.Role.STUDENT, is_active=True
        ).exists():
            raise ValidationError({"user": "User must have an active student membership in this institution."})

    def __str__(self):
        return f"{self.registration_number} — {self.user.get_full_name() or self.user.email}"


class CourseOffering(CampusOwnedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="offerings")
    semester = models.ForeignKey(Semester, on_delete=models.PROTECT, related_name="offerings")
    faculty = models.ForeignKey(Faculty, on_delete=models.PROTECT, null=True, blank=True, related_name="course_offerings")
    section_code = models.CharField(max_length=30, blank=True)
    capacity = models.PositiveSmallIntegerField(default=60)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["semester__academic_year", "semester__number", "course__code"]
        constraints = [models.UniqueConstraint(fields=("institution", "course", "semester", "section_code"), name="uniq_course_offering")]

    def clean(self):
        for field_name in ("course", "semester", "faculty"):
            related = getattr(self, field_name, None)
            if related and related.institution_id != self.institution_id:
                raise ValidationError({field_name: "Selected record must belong to the same institution."})

    def __str__(self):
        return f"{self.course.code} · {self.semester}"


class CourseEnrollment(CampusOwnedModel):
    class Status(models.TextChoices):
        ENROLLED = "enrolled", "Enrolled"
        COMPLETED = "completed", "Completed"
        DROPPED = "dropped", "Dropped"

    id = models.BigAutoField(primary_key=True)
    student = models.ForeignKey(CampusStudent, on_delete=models.PROTECT, related_name="course_enrollments")
    offering = models.ForeignKey(CourseOffering, on_delete=models.PROTECT, related_name="enrollments")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ENROLLED)
    grade = models.CharField(max_length=8, blank=True)
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("institution", "student", "offering"), name="uniq_student_course_offering")]
        indexes = [models.Index(fields=("institution", "offering", "status"))]

    def clean(self):
        if self.student_id and self.student.institution_id != self.institution_id:
            raise ValidationError({"student": "Student must belong to the same institution."})
        if self.offering_id and self.offering.institution_id != self.institution_id:
            raise ValidationError({"offering": "Course offering must belong to the same institution."})

    def __str__(self):
        return f"{self.student.registration_number} · {self.offering.course.code}"
