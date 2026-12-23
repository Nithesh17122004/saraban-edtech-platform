from pathlib import Path
from decimal import Decimal, InvalidOperation
from django.db.models import Count, Q
from django.http import FileResponse
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from accounts.models import Membership
from accounts.permissions import HasActiveInstitutionMembership
from schools.models import StudentEnrollment
from campuses.models import CourseEnrollment
from .models import Assignment, AssignmentSubmission, ALLOWED_SUBMISSION_EXTENSIONS
from .serializers import AssignmentSerializer, AssignmentSubmissionSerializer, MAX_FILE_SIZE
STAFF=(Membership.Role.INSTITUTION_ADMIN,Membership.Role.TEACHER)
def targeted(assignment,user):
    if assignment.scope=="school": return StudentEnrollment.objects.filter(institution=assignment.institution,student__user=user,section=assignment.section,academic_year__is_current=True,status=StudentEnrollment.Status.ACTIVE).exists()
    return CourseEnrollment.objects.filter(institution=assignment.institution,student__user=user,offering=assignment.course_offering,status=CourseEnrollment.Status.ENROLLED).exists()
class AssignmentViewSet(viewsets.ModelViewSet):
    serializer_class=AssignmentSerializer; permission_classes=[HasActiveInstitutionMembership]; parser_classes=[JSONParser,MultiPartParser,FormParser]; http_method_names=["get","post","patch","head","options"]
    def get_queryset(self):
        qs=Assignment.objects.filter(institution=self.request.institution).select_related("syllabus_document","section__school_class","class_subject__subject","course_offering__course","course_offering__semester","created_by").prefetch_related("submissions__student").annotate(submission_count=Count("submissions",distinct=True))
        role=self.request.membership.role
        if role==Membership.Role.STUDENT: qs=qs.filter(is_published=True).filter(Q(scope="school",section__enrollments__student__user=self.request.user,section__enrollments__academic_year__is_current=True,section__enrollments__status="active")|Q(scope="campus",course_offering__enrollments__student__user=self.request.user,course_offering__enrollments__status="enrolled")).distinct()
        elif role==Membership.Role.TEACHER: qs=qs.filter(Q(scope="school",class_subject__teacher__user=self.request.user)|Q(scope="campus",course_offering__faculty__user=self.request.user)|Q(created_by=self.request.user)).distinct()
        return qs
    def perform_create(self,serializer):
        if self.request.membership.role not in STAFF: raise PermissionDenied("Only faculty/teachers can create coursework assignments.")
        a=serializer.validated_data.get("attachment"); serializer.save(institution=self.request.institution,created_by=self.request.user,attachment_name=Path(a.name).name[:255] if a else "")
    def perform_update(self,serializer):
        obj=self.get_object()
        if self.request.membership.role!=Membership.Role.INSTITUTION_ADMIN and obj.created_by_id!=self.request.user.id: raise PermissionDenied("Only the assigning faculty member or administrator can edit this assignment.")
        a=serializer.validated_data.get("attachment"); serializer.save(attachment_name=Path(a.name).name[:255] if a else obj.attachment_name)
    @action(detail=True,methods=["get"],url_path="download-attachment")
    def download_attachment(self,request,pk=None):
        obj=self.get_object()
        if not obj.attachment: raise ValidationError("No attachment is available.")
        return FileResponse(obj.attachment.open("rb"),as_attachment=True,filename=obj.attachment_name or "assignment-file")
    @action(detail=True,methods=["get","post"],parser_classes=[MultiPartParser,FormParser])
    def submit(self,request,pk=None):
        obj=self.get_object()
        if request.membership.role!=Membership.Role.STUDENT: raise PermissionDenied("Only enrolled students can submit coursework.")
        if not targeted(obj,request.user): raise PermissionDenied("This assignment is not assigned to your enrollment.")
        if not obj.is_published: raise ValidationError("This assignment is not published.")
        if request.method=="GET":
            item=obj.submissions.filter(student=request.user).first(); return Response(AssignmentSubmissionSerializer(item).data if item else None)
        upload=request.FILES.get("file")
        if not upload: raise ValidationError({"file":"Attach your completed coursework file."})
        if upload.size>MAX_FILE_SIZE: raise ValidationError({"file":"Submission must be 25 MB or smaller."})
        if Path(upload.name).suffix.lower() not in ALLOWED_SUBMISSION_EXTENSIONS: raise ValidationError({"file":"Unsupported submission file type."})
        late=timezone.now()>obj.due_at
        if late and not obj.allow_late_submissions: raise ValidationError("The submission deadline has passed. Late submissions are disabled.")
        item=obj.submissions.filter(student=request.user).first()
        if item and item.status==AssignmentSubmission.Status.GRADED: raise ValidationError("This submission has already been graded and cannot be replaced.")
        if item:
            if item.file: item.file.delete(save=False)
            item.file=upload; item.original_filename=Path(upload.name).name[:255]; item.file_size=upload.size; item.submitted_at=timezone.now(); item.is_late=late; item.status="submitted"; item.save()
        else: item=AssignmentSubmission.objects.create(assignment=obj,student=request.user,file=upload,original_filename=Path(upload.name).name[:255],file_size=upload.size,is_late=late)
        return Response(AssignmentSubmissionSerializer(item).data,status=status.HTTP_201_CREATED)
class SubmissionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class=AssignmentSubmissionSerializer; permission_classes=[HasActiveInstitutionMembership]
    def get_queryset(self):
        qs=AssignmentSubmission.objects.filter(assignment__institution=self.request.institution).select_related("assignment","student","graded_by")
        if self.request.membership.role==Membership.Role.STUDENT: return qs.filter(student=self.request.user)
        if self.request.membership.role==Membership.Role.TEACHER: return qs.filter(Q(assignment__created_by=self.request.user)|Q(assignment__class_subject__teacher__user=self.request.user)|Q(assignment__course_offering__faculty__user=self.request.user)).distinct()
        return qs
    @action(detail=True,methods=["get"],url_path="download")
    def download(self,request,pk=None):
        item=self.get_object(); return FileResponse(item.file.open("rb"),as_attachment=True,filename=item.original_filename)
    @action(detail=True,methods=["post"],url_path="grade")
    def grade(self,request,pk=None):
        if request.membership.role not in STAFF: raise PermissionDenied("Only faculty can grade submissions.")
        item=self.get_object()
        if request.membership.role==Membership.Role.TEACHER and item.assignment.created_by_id!=request.user.id and not (item.assignment.class_subject_id and item.assignment.class_subject.teacher_id and item.assignment.class_subject.teacher.user_id==request.user.id) and not (item.assignment.course_offering_id and item.assignment.course_offering.faculty_id and item.assignment.course_offering.faculty.user_id==request.user.id): raise PermissionDenied("Only the faculty assigned to this class/course can grade this submission.")
        try: marks=Decimal(str(request.data.get("marks_awarded")))
        except (InvalidOperation,TypeError): raise ValidationError({"marks_awarded":"Enter valid marks."})
        if not marks.is_finite() or marks<0 or marks>item.assignment.max_marks: raise ValidationError({"marks_awarded":f"Marks must be between 0 and {item.assignment.max_marks}."})
        item.marks_awarded=marks; item.feedback=str(request.data.get("feedback","")); item.status="graded"; item.graded_by=request.user; item.graded_at=timezone.now(); item.save(update_fields=["marks_awarded","feedback","status","graded_by","graded_at"])
        return Response(self.get_serializer(item).data)
