import uuid
from django.db import models
from django.core.exceptions import ValidationError


class InstitutionOwnedModel(models.Model):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE)

    class Meta:
        abstract = True


class AcademicYear(InstitutionOwnedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=40)
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-start_date"]
        constraints = [
            models.UniqueConstraint(fields=("institution", "name"), name="uniq_school_year_name"),
            models.UniqueConstraint(fields=("institution",), condition=models.Q(is_current=True), name="uniq_current_school_year"),
        ]

    def clean(self):
        if self.end_date <= self.start_date:
            raise ValidationError({"end_date": "End date must be after start date."})

    def __str__(self):
        return f"{self.name} — {self.institution.slug}"


class SchoolClass(InstitutionOwnedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=80)
    code = models.SlugField(max_length=40)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "name"]
        constraints = [models.UniqueConstraint(fields=("institution", "code"), name="uniq_school_class_code")]

    def __str__(self):
        return self.name


class Section(InstitutionOwnedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, related_name="sections")
    name = models.CharField(max_length=40)
    capacity = models.PositiveSmallIntegerField(default=40)
    room = models.CharField(max_length=40, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["school_class__sort_order", "name"]
        constraints = [models.UniqueConstraint(fields=("institution", "school_class", "name"), name="uniq_section_per_class")]

    def clean(self):
        if self.school_class_id and self.institution_id and self.school_class.institution_id != self.institution_id:
            raise ValidationError({"school_class": "Class must belong to the same institution."})

    def __str__(self):
        return f"{self.school_class.name} - {self.name}"


class Subject(InstitutionOwnedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    code = models.SlugField(max_length=40)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=("institution", "code"), name="uniq_school_subject_code")]

    def __str__(self):
        return self.name


class Teacher(InstitutionOwnedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="school_teacher_profiles")
    employee_code = models.CharField(max_length=40)
    phone = models.CharField(max_length=25, blank=True)
    joined_on = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("institution", "employee_code"), name="uniq_teacher_employee_code"),
            models.UniqueConstraint(fields=("institution", "user"), name="uniq_teacher_user"),
        ]

    def clean(self):
        from accounts.models import Membership
        if self.user_id and self.institution_id and not Membership.objects.filter(
            user_id=self.user_id, institution_id=self.institution_id,
            role=Membership.Role.TEACHER, is_active=True
        ).exists():
            raise ValidationError({"user": "User must have an active teacher membership in this institution."})

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.email} ({self.employee_code})"


class Student(InstitutionOwnedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="school_student_profiles")
    admission_number = models.CharField(max_length=40)
    date_of_birth = models.DateField(null=True, blank=True)
    guardian_name = models.CharField(max_length=150, blank=True)
    guardian_phone = models.CharField(max_length=25, blank=True)
    admitted_on = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("institution", "admission_number"), name="uniq_student_admission_no"),
            models.UniqueConstraint(fields=("institution", "user"), name="uniq_student_user"),
        ]

    def clean(self):
        from accounts.models import Membership
        if self.user_id and self.institution_id and not Membership.objects.filter(
            user_id=self.user_id, institution_id=self.institution_id,
            role=Membership.Role.STUDENT, is_active=True
        ).exists():
            raise ValidationError({"user": "User must have an active student membership in this institution."})

    def __str__(self):
        return f"{self.admission_number} — {self.user.get_full_name() or self.user.email}"


class ClassSubject(InstitutionOwnedModel):
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="class_subjects")
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="class_subjects")
    teacher = models.ForeignKey(Teacher, on_delete=models.PROTECT, null=True, blank=True, related_name="teaching_assignments")

    class Meta:
        constraints = [models.UniqueConstraint(fields=("institution", "school_class", "subject"), name="uniq_class_subject")]
        ordering = ["school_class__sort_order", "subject__name"]

    def clean(self):
        for field_name in ("school_class", "subject", "teacher"):
            obj = getattr(self, field_name, None)
            if obj and obj.institution_id != self.institution_id:
                raise ValidationError({field_name: "Related record must belong to the same institution."})


class StudentEnrollment(InstitutionOwnedModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        WITHDRAWN = "withdrawn", "Withdrawn"

    student = models.ForeignKey(Student, on_delete=models.PROTECT, related_name="enrollments")
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT, related_name="enrollments")
    section = models.ForeignKey(Section, on_delete=models.PROTECT, related_name="enrollments")
    roll_number = models.CharField(max_length=30)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("institution", "academic_year", "student"), name="uniq_student_year_enrollment"),
            models.UniqueConstraint(fields=("institution", "academic_year", "section", "roll_number"), name="uniq_roll_per_section_year"),
        ]
        indexes = [models.Index(fields=("institution", "academic_year", "section", "status"))]

    def clean(self):
        if self.student_id and self.student.institution_id != self.institution_id:
            raise ValidationError({"student": "Student must belong to the same institution."})
        if self.academic_year_id and self.academic_year.institution_id != self.institution_id:
            raise ValidationError({"academic_year": "Academic year must belong to the same institution."})
        if self.section_id and self.section.institution_id != self.institution_id:
            raise ValidationError({"section": "Section must belong to the same institution."})
