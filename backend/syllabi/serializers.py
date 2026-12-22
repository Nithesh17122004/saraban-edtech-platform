from pathlib import Path
from rest_framework import serializers
from .models import SyllabusDocument


MAX_SYLLABUS_BYTES = 20 * 1024 * 1024


class SyllabusDocumentSerializer(serializers.ModelSerializer):
    file = serializers.FileField(write_only=True, required=True)
    file_name = serializers.CharField(source="original_filename", read_only=True)
    download_endpoint = serializers.SerializerMethodField()

    class Meta:
        model = SyllabusDocument
        fields = (
            "id", "title", "description", "target_type", "academic_year",
            "school_class", "subject", "programme", "course", "semester",
            "file", "file_name", "file_size", "download_endpoint",
            "uploaded_by", "created_at", "updated_at", "is_active",
        )
        read_only_fields = ("id", "file_name", "file_size", "download_endpoint", "uploaded_by", "created_at", "updated_at", "is_active")

    def get_download_endpoint(self, obj):
        return f"/api/syllabi/documents/{obj.pk}/download/"

    def validate_file(self, value):
        if value.size > MAX_SYLLABUS_BYTES:
            raise serializers.ValidationError("PDF files must be 20 MB or smaller.")
        if Path(value.name).suffix.lower() != ".pdf":
            raise serializers.ValidationError("Only PDF files are accepted.")
        header = value.read(5)
        value.seek(0)
        if header != b"%PDF-":
            raise serializers.ValidationError("The uploaded file does not have a valid PDF signature.")
        return value

    def validate(self, attrs):
        attrs = super().validate(attrs)
        request = self.context["request"]
        institution = request.institution
        target_type = attrs.get("target_type", getattr(self.instance, "target_type", None))
        school_class = attrs.get("school_class", getattr(self.instance, "school_class", None))
        subject = attrs.get("subject", getattr(self.instance, "subject", None))
        programme = attrs.get("programme", getattr(self.instance, "programme", None))
        course = attrs.get("course", getattr(self.instance, "course", None))
        semester = attrs.get("semester", getattr(self.instance, "semester", None))

        if target_type == SyllabusDocument.TargetType.SCHOOL:
            if institution.institution_type != "school":
                raise serializers.ValidationError({"target_type": "School syllabus documents require a school institution."})
            if not school_class or not subject or programme or course or semester:
                raise serializers.ValidationError("Select a class and subject for a school syllabus.")
            related = (school_class, subject)
        elif target_type == SyllabusDocument.TargetType.CAMPUS:
            if institution.institution_type not in ("college", "university"):
                raise serializers.ValidationError({"target_type": "Campus syllabus documents require a college or university."})
            if not programme or not course or not semester or school_class or subject:
                raise serializers.ValidationError("Select a programme, course and semester for a campus syllabus.")
            related = (programme, course, semester)
        else:
            raise serializers.ValidationError({"target_type": "Choose school or campus."})

        for item in related:
            if item.institution_id != institution.id:
                raise serializers.ValidationError("All syllabus mappings must belong to the selected institution.")
        return attrs
