from rest_framework import serializers
from accounts.models import Membership
from .models import AcademicYear, SchoolClass, Section, Subject, Teacher, Student, ClassSubject, StudentEnrollment


class TenantModelSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        attrs = super().validate(attrs)
        institution = self.context["request"].institution
        for field in ("school_class", "subject", "teacher", "student", "academic_year", "section"):
            related = attrs.get(field)
            if related is not None and related.institution_id != institution.id:
                raise serializers.ValidationError({field: "Selected record belongs to another institution."})
        user = attrs.get("user")
        if user is not None and self.Meta.model in (Teacher, Student):
            required_role = Membership.Role.TEACHER if self.Meta.model is Teacher else Membership.Role.STUDENT
            if not Membership.objects.filter(
                user=user, institution=institution, role=required_role, is_active=True
            ).exists():
                raise serializers.ValidationError({"user": f"User must have an active {required_role} membership in this institution."})
        return attrs


class AcademicYearSerializer(TenantModelSerializer):
    def validate(self, attrs):
        attrs = super().validate(attrs)
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if start and end and end <= start:
            raise serializers.ValidationError({"end_date": "End date must be after start date."})
        return attrs

    class Meta:
        model = AcademicYear
        fields = ("id", "name", "start_date", "end_date", "is_current", "is_active", "created_at")
        read_only_fields = ("id", "created_at")


class SchoolClassSerializer(TenantModelSerializer):
    class Meta:
        model = SchoolClass
        fields = ("id", "name", "code", "sort_order", "is_active")
        read_only_fields = ("id",)


class SectionSerializer(TenantModelSerializer):
    class_name = serializers.CharField(source="school_class.name", read_only=True)

    class Meta:
        model = Section
        fields = ("id", "school_class", "class_name", "name", "capacity", "room", "is_active")
        read_only_fields = ("id", "class_name")


class SubjectSerializer(TenantModelSerializer):
    class Meta:
        model = Subject
        fields = ("id", "name", "code", "description", "is_active")
        read_only_fields = ("id",)


class TeacherSerializer(TenantModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.CharField(source="user.get_full_name", read_only=True)

    class Meta:
        model = Teacher
        fields = ("id", "user", "email", "full_name", "employee_code", "phone", "joined_on", "is_active")
        read_only_fields = ("id", "email", "full_name")


class StudentSerializer(TenantModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.CharField(source="user.get_full_name", read_only=True)

    class Meta:
        model = Student
        fields = ("id", "user", "email", "full_name", "admission_number", "date_of_birth", "guardian_name", "guardian_phone", "admitted_on", "is_active")
        read_only_fields = ("id", "email", "full_name")


class ClassSubjectSerializer(TenantModelSerializer):
    class Meta:
        model = ClassSubject
        fields = ("id", "school_class", "subject", "teacher")
        read_only_fields = ("id",)


class StudentEnrollmentSerializer(TenantModelSerializer):
    student_name = serializers.CharField(source="student.user.get_full_name", read_only=True)
    section_name = serializers.CharField(source="section.name", read_only=True)
    class_name = serializers.CharField(source="section.school_class.name", read_only=True)

    class Meta:
        model = StudentEnrollment
        fields = ("id", "student", "student_name", "academic_year", "section", "section_name", "class_name", "roll_number", "status", "enrolled_at")
        read_only_fields = ("id", "student_name", "section_name", "class_name", "enrolled_at")
