from rest_framework import serializers
from .models import AttendanceSession, AttendanceRecord


class AttendanceRecordSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()
    student_email = serializers.EmailField(source="student.email", read_only=True)

    class Meta:
        model = AttendanceRecord
        fields = ("id", "student", "student_name", "student_email", "status", "note", "marked_at")
        read_only_fields = fields

    def get_student_name(self, obj):
        return obj.student.get_full_name() or obj.student.email


class AttendanceSessionSerializer(serializers.ModelSerializer):
    records = AttendanceRecordSerializer(many=True, read_only=True)
    target_name = serializers.SerializerMethodField()
    total_students = serializers.IntegerField(read_only=True)

    class Meta:
        model = AttendanceSession
        fields = ("id", "scope", "session_date", "title", "section", "course_offering", "target_name", "state", "total_students", "records", "created_at")
        read_only_fields = ("id", "target_name", "state", "total_students", "records", "created_at")

    def get_target_name(self, obj):
        if obj.section_id:
            return f"{obj.section.school_class.name} · {obj.section.name}"
        return f"{obj.course_offering.course.code} · {obj.course_offering.course.title}"

    def validate(self, attrs):
        request = self.context["request"]
        institution = request.institution
        scope = attrs.get("scope", getattr(self.instance, "scope", None))
        section = attrs.get("section", getattr(self.instance, "section", None))
        offering = attrs.get("course_offering", getattr(self.instance, "course_offering", None))
        if scope == AttendanceSession.Scope.SCHOOL:
            if not section or section.institution_id != institution.id or offering:
                raise serializers.ValidationError("Select a school section belonging to this institution.")
        elif scope == AttendanceSession.Scope.CAMPUS:
            if not offering or offering.institution_id != institution.id or section:
                raise serializers.ValidationError("Select a course offering belonging to this institution.")
        else:
            raise serializers.ValidationError({"scope": "Unsupported attendance scope."})
        if self.instance and self.instance.state == AttendanceSession.State.CLOSED:
            raise serializers.ValidationError("Closed attendance sessions cannot be edited.")
        return attrs
