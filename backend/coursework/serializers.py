from pathlib import Path
from rest_framework import serializers
from .models import Assignment, AssignmentSubmission, ALLOWED_SUBMISSION_EXTENSIONS
MAX_FILE_SIZE = 25 * 1024 * 1024
class AssignmentSubmissionSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()
    student_email = serializers.EmailField(source="student.email", read_only=True)
    file_url = serializers.SerializerMethodField()
    class Meta:
        model = AssignmentSubmission
        fields = ("id","student","student_name","student_email","file_url","original_filename","file_size","submitted_at","is_late","status","marks_awarded","feedback","graded_at")
        read_only_fields = fields
    def get_student_name(self,obj): return obj.student.get_full_name() or obj.student.email
    def get_file_url(self,obj): return f"/api/coursework/submissions/{obj.pk}/download/"
class AssignmentSerializer(serializers.ModelSerializer):
    submissions = serializers.SerializerMethodField()
    submission_count = serializers.IntegerField(read_only=True)
    my_submission = serializers.SerializerMethodField()
    attachment_url = serializers.SerializerMethodField()
    target_name = serializers.SerializerMethodField()
    class Meta:
        model = Assignment
        fields = ("id","scope","title","instructions","syllabus_document","syllabus_unit","syllabus_topic","section","class_subject","course_offering","attachment","attachment_name","attachment_url","due_at","allow_late_submissions","max_marks","is_published","target_name","submission_count","submissions","my_submission","created_by","created_at")
        read_only_fields = ("id","attachment_name","attachment_url","target_name","submission_count","submissions","my_submission","created_by","created_at")
    def get_submissions(self,obj):
        req=self.context.get("request")
        if req and req.membership.role in ("teacher","institution_admin"):
            return AssignmentSubmissionSerializer(obj.submissions.all(),many=True).data
        return []
    def get_attachment_url(self,obj): return f"/api/coursework/assignments/{obj.pk}/download-attachment/" if obj.attachment else None
    def get_target_name(self,obj):
        return f"{obj.section.school_class.name} · {obj.section.name} · {obj.class_subject.subject.name}" if obj.scope == "school" else f"{obj.course_offering.course.code} · {obj.course_offering.course.title}"
    def get_my_submission(self,obj):
        req=self.context.get("request"); item=obj.submissions.filter(student=req.user).first() if req and req.user.is_authenticated else None
        return AssignmentSubmissionSerializer(item).data if item else None
    def validate_attachment(self,value):
        if value.size>MAX_FILE_SIZE: raise serializers.ValidationError("Assignment attachments must be 25 MB or smaller.")
        if Path(value.name).suffix.lower() not in ALLOWED_SUBMISSION_EXTENSIONS: raise serializers.ValidationError("Unsupported attachment type.")
        return value
    def validate(self,attrs):
        req=self.context["request"]; inst=req.institution
        scope=attrs.get("scope",getattr(self.instance,"scope",None)); doc=attrs.get("syllabus_document",getattr(self.instance,"syllabus_document",None))
        section=attrs.get("section",getattr(self.instance,"section",None)); cs=attrs.get("class_subject",getattr(self.instance,"class_subject",None)); offering=attrs.get("course_offering",getattr(self.instance,"course_offering",None))
        if not doc or doc.institution_id!=inst.id or not doc.is_active: raise serializers.ValidationError({"syllabus_document":"Select an active syllabus document from this institution."})
        if scope=="school":
            if inst.institution_type!="school" or not section or not cs or offering or doc.target_type!="school": raise serializers.ValidationError("Select a school section, its subject and matching school syllabus.")
            if section.institution_id!=inst.id or cs.institution_id!=inst.id or section.school_class_id!=cs.school_class_id or doc.school_class_id!=section.school_class_id or doc.subject_id!=cs.subject_id: raise serializers.ValidationError("Section, subject and syllabus mapping must match within this institution.")
            if req.membership.role=="teacher" and (not cs.teacher_id or cs.teacher.user_id!=req.user.id): raise serializers.ValidationError("You can assign coursework only to your own teaching classes.")
        elif scope=="campus":
            if inst.institution_type not in ("college","university") or not offering or section or cs or doc.target_type!="campus": raise serializers.ValidationError("Select a college course offering and matching campus syllabus.")
            if offering.institution_id!=inst.id or doc.course_id!=offering.course_id or doc.programme_id!=offering.semester.programme_id or doc.semester_id!=offering.semester_id: raise serializers.ValidationError("Course offering and syllabus mapping must match within this institution.")
            if req.membership.role=="teacher" and (not offering.faculty_id or offering.faculty.user_id!=req.user.id): raise serializers.ValidationError("You can assign coursework only to your own course offerings.")
        else: raise serializers.ValidationError({"scope":"Choose school or campus."})
        if attrs.get("max_marks",getattr(self.instance,"max_marks",100))<=0: raise serializers.ValidationError({"max_marks":"Maximum marks must be greater than zero."})
        return attrs
