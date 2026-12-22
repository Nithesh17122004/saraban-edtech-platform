from rest_framework import serializers
from accounts.models import Membership
from .models import Department, Programme, Semester, Course, Faculty, CampusStudent, CourseOffering, CourseEnrollment


class CampusTenantSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        attrs = super().validate(attrs)
        institution = self.context["request"].institution
        for field in ("department", "programme", "semester", "course", "faculty", "student", "offering"):
            related = attrs.get(field)
            if related is not None and related.institution_id != institution.id:
                raise serializers.ValidationError({field: "Selected record belongs to another institution."})
        user = attrs.get("user")
        if user is not None and self.Meta.model in (Faculty, CampusStudent):
            required_role = Membership.Role.TEACHER if self.Meta.model is Faculty else Membership.Role.STUDENT
            if not Membership.objects.filter(user=user, institution=institution, role=required_role, is_active=True).exists():
                raise serializers.ValidationError({"user": f"User must have an active {required_role} membership in this institution."})
        return attrs


class DepartmentSerializer(CampusTenantSerializer):
    class Meta:
        model = Department
        fields = ("id", "name", "code", "description", "is_active")
        read_only_fields = ("id",)


class ProgrammeSerializer(CampusTenantSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    class Meta:
        model = Programme
        fields = ("id", "department", "department_name", "name", "code", "award_type", "duration_semesters", "is_active")
        read_only_fields = ("id", "department_name")


class SemesterSerializer(CampusTenantSerializer):
    programme_name = serializers.CharField(source="programme.name", read_only=True)
    class Meta:
        model = Semester
        fields = ("id", "programme", "programme_name", "number", "academic_year", "starts_on", "ends_on", "is_current", "is_active")
        read_only_fields = ("id", "programme_name")

    def validate(self, attrs):
        attrs = super().validate(attrs)
        start = attrs.get("starts_on", getattr(self.instance, "starts_on", None))
        end = attrs.get("ends_on", getattr(self.instance, "ends_on", None))
        if start and end and end <= start:
            raise serializers.ValidationError({"ends_on": "Semester end date must be after its start date."})
        return attrs


class CourseSerializer(CampusTenantSerializer):
    class Meta:
        model = Course
        fields = ("id", "title", "code", "credits", "description", "is_active")
        read_only_fields = ("id",)


class FacultySerializer(CampusTenantSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.CharField(source="user.get_full_name", read_only=True)
    class Meta:
        model = Faculty
        fields = ("id", "user", "email", "full_name", "department", "department_name", "employee_id", "designation", "joined_on", "is_active")
        read_only_fields = ("id", "email", "full_name", "department_name")


class CampusStudentSerializer(CampusTenantSerializer):
    programme_name = serializers.CharField(source="programme.name", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.CharField(source="user.get_full_name", read_only=True)
    class Meta:
        model = CampusStudent
        fields = ("id", "user", "email", "full_name", "programme", "programme_name", "registration_number", "admission_year", "is_active")
        read_only_fields = ("id", "email", "full_name", "programme_name")


class CourseOfferingSerializer(CampusTenantSerializer):
    course_code = serializers.CharField(source="course.code", read_only=True)
    course_title = serializers.CharField(source="course.title", read_only=True)
    semester_label = serializers.SerializerMethodField()
    def get_semester_label(self, obj):
        return str(obj.semester)

    class Meta:
        model = CourseOffering
        fields = ("id", "course", "course_code", "course_title", "semester", "semester_label", "faculty", "section_code", "capacity", "is_active")
        read_only_fields = ("id", "course_code", "course_title", "semester_label")


class CourseEnrollmentSerializer(CampusTenantSerializer):
    student_name = serializers.CharField(source="student.user.get_full_name", read_only=True)
    registration_number = serializers.CharField(source="student.registration_number", read_only=True)
    course_code = serializers.CharField(source="offering.course.code", read_only=True)
    class Meta:
        model = CourseEnrollment
        fields = ("id", "student", "student_name", "registration_number", "offering", "course_code", "status", "grade", "enrolled_at")
        read_only_fields = ("id", "student_name", "registration_number", "course_code", "enrolled_at")
