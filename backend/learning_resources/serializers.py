from pathlib import Path
from urllib.parse import urlparse
from rest_framework import serializers
from .models import LearningResource

MAX_RESOURCE_BYTES = 100 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx", ".txt", ".md", ".jpg", ".jpeg", ".png", ".mp4", ".mp3", ".zip"}

class LearningResourceSerializer(serializers.ModelSerializer):
    file = serializers.FileField(required=False, allow_null=True, write_only=True)
    file_name = serializers.CharField(source="original_filename", read_only=True)
    download_url = serializers.SerializerMethodField()
    target_name = serializers.SerializerMethodField()

    class Meta:
        model = LearningResource
        fields = ("id", "scope", "title", "description", "resource_type", "file", "file_name", "download_url", "external_url", "section", "class_subject", "course_offering", "syllabus_document", "syllabus_unit", "syllabus_topic", "is_published", "target_name", "uploaded_by", "created_at", "updated_at")
        read_only_fields = ("id", "file_name", "download_url", "target_name", "uploaded_by", "created_at", "updated_at")

    def get_download_url(self, obj):
        return f"/api/learning-resources/{obj.pk}/download/" if obj.file else None

    def get_target_name(self, obj):
        if obj.scope == "school":
            return f"{obj.section.school_class.name} · {obj.section.name} · {obj.class_subject.subject.name}"
        return f"{obj.course_offering.course.code} · {obj.course_offering.course.title}"

    def validate_file(self, value):
        if value.size > MAX_RESOURCE_BYTES:
            raise serializers.ValidationError("Learning resources must be 100 MB or smaller.")
        if Path(value.name).suffix.lower() not in ALLOWED_EXTENSIONS:
            raise serializers.ValidationError("Unsupported resource file type.")
        return value

    def validate(self, attrs):
        req = self.context["request"]
        inst = req.institution
        scope = attrs.get("scope", getattr(self.instance, "scope", None))
        resource_type = attrs.get("resource_type", getattr(self.instance, "resource_type", "file"))
        section = attrs.get("section", getattr(self.instance, "section", None))
        cs = attrs.get("class_subject", getattr(self.instance, "class_subject", None))
        offering = attrs.get("course_offering", getattr(self.instance, "course_offering", None))
        doc = attrs.get("syllabus_document", getattr(self.instance, "syllabus_document", None))
        upload = attrs.get("file")
        external = attrs.get("external_url", getattr(self.instance, "external_url", ""))
        if resource_type == "file" and not (upload or (self.instance and self.instance.file)):
            raise serializers.ValidationError({"file": "Upload a learning resource file."})
        if resource_type == "link":
            parsed = urlparse(external)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                raise serializers.ValidationError({"external_url": "Enter a valid HTTPS or HTTP learning link."})
            if upload:
                raise serializers.ValidationError({"file": "External links cannot include an uploaded file."})
        if resource_type not in ("file", "link"):
            raise serializers.ValidationError({"resource_type": "Choose file or link."})
        if doc and doc.institution_id != inst.id:
            raise serializers.ValidationError({"syllabus_document": "Select a syllabus document from this institution."})
        if scope == "school":
            if inst.institution_type != "school" or not section or not cs or offering:
                raise serializers.ValidationError("Select a school section and its subject.")
            if section.institution_id != inst.id or cs.institution_id != inst.id or section.school_class_id != cs.school_class_id:
                raise serializers.ValidationError("Section and subject must belong to the same school class and institution.")
            if doc and (doc.target_type != "school" or doc.school_class_id != section.school_class_id or doc.subject_id != cs.subject_id):
                raise serializers.ValidationError("The syllabus must match the selected school class and subject.")
            if req.membership.role == "teacher" and (not cs.teacher_id or cs.teacher.user_id != req.user.id):
                raise serializers.ValidationError("You can publish resources only for your assigned teaching classes.")
        elif scope == "campus":
            if inst.institution_type not in ("college", "university") or not offering or section or cs:
                raise serializers.ValidationError("Select a college course offering.")
            if offering.institution_id != inst.id:
                raise serializers.ValidationError("Course offering must belong to this institution.")
            if doc and (doc.target_type != "campus" or doc.course_id != offering.course_id or doc.semester_id != offering.semester_id):
                raise serializers.ValidationError("The syllabus must match the selected course offering.")
            if req.membership.role == "teacher" and (not offering.faculty_id or offering.faculty.user_id != req.user.id):
                raise serializers.ValidationError("You can publish resources only for your assigned course offerings.")
        else:
            raise serializers.ValidationError({"scope": "Choose school or campus."})
        return attrs
