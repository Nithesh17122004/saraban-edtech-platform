from django.db import transaction
from django.db.models import Count
from django.utils.dateparse import parse_date
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.models import Membership
from accounts.permissions import HasActiveInstitutionMembership
from schools.models import StudentEnrollment
from campuses.models import CourseEnrollment
from .models import AttendanceSession, AttendanceRecord
from .serializers import AttendanceSessionSerializer

STAFF_ROLES = (Membership.Role.INSTITUTION_ADMIN, Membership.Role.TEACHER)


def enrolled_user_ids(session):
    if session.scope == AttendanceSession.Scope.SCHOOL:
        return list(StudentEnrollment.objects.filter(
            institution=session.institution, section=session.section,
            academic_year__is_current=True, status=StudentEnrollment.Status.ACTIVE,
            student__is_active=True,
        ).values_list("student__user_id", flat=True))
    return list(CourseEnrollment.objects.filter(
        institution=session.institution, offering=session.course_offering,
        status=CourseEnrollment.Status.ENROLLED, student__is_active=True,
    ).values_list("student__user_id", flat=True))


class AttendanceSessionViewSet(viewsets.ModelViewSet):
    serializer_class = AttendanceSessionSerializer
    permission_classes = [HasActiveInstitutionMembership]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        qs = AttendanceSession.objects.filter(institution=self.request.institution).select_related(
            "section__school_class", "course_offering__course", "created_by"
        ).prefetch_related("records__student").annotate(total_students=Count("records"))
        if self.request.membership.role == Membership.Role.STUDENT:
            return qs.filter(records__student=self.request.user).distinct()
        return qs

    def perform_create(self, serializer):
        if self.request.membership.role not in STAFF_ROLES:
            raise PermissionDenied("Only teachers and institution administrators can create attendance sessions.")
        serializer.save(institution=self.request.institution, created_by=self.request.user)

    def perform_update(self, serializer):
        if self.request.membership.role not in STAFF_ROLES:
            raise PermissionDenied("Only institution staff can update attendance sessions.")
        serializer.save()

    @action(detail=True, methods=["post"])
    def mark(self, request, pk=None):
        if request.membership.role not in STAFF_ROLES:
            raise PermissionDenied("Only institution staff can mark attendance.")
        session = self.get_object()
        if session.state != AttendanceSession.State.OPEN:
            raise ValidationError("This attendance session is closed.")
        rows = request.data.get("records")
        if not isinstance(rows, list) or not rows:
            raise ValidationError({"records": "Provide a non-empty list of attendance records."})
        # Normalize UUID primary keys before comparing with string IDs from JSON.
        allowed = {str(user_id) for user_id in enrolled_user_ids(session)}
        seen = set()
        for row in rows:
            if not isinstance(row, dict):
                raise ValidationError({"records": "Each record must be an object."})
            student_id = str(row.get("student_id", ""))
            if student_id not in allowed or student_id in seen:
                raise ValidationError({"records": "Students must be enrolled in this class/course and appear only once."})
            if row.get("status") not in AttendanceRecord.Status.values:
                raise ValidationError({"records": "Use present, absent, late, or excused status."})
            seen.add(student_id)
        with transaction.atomic():
            for row in rows:
                AttendanceRecord.objects.update_or_create(
                    session=session, student_id=row["student_id"],
                    defaults={"status": row["status"], "note": str(row.get("note", ""))[:240], "marked_by": request.user},
                )
        return Response(self.get_serializer(session).data)

    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        if request.membership.role not in STAFF_ROLES:
            raise PermissionDenied("Only institution staff can close attendance.")
        session = self.get_object()
        session.state = AttendanceSession.State.CLOSED
        session.save(update_fields=["state"])
        return Response(self.get_serializer(session).data)


class MyAttendanceView(APIView):
    permission_classes = [HasActiveInstitutionMembership]

    def get(self, request):
        if request.membership.role != Membership.Role.STUDENT:
            raise PermissionDenied("This summary is available to student memberships.")
        qs = AttendanceRecord.objects.filter(
            student=request.user, session__institution=request.institution
        ).select_related("session__section__school_class", "session__course_offering__course").order_by("-session__session_date")
        totals = {status: qs.filter(status=status).count() for status, _ in AttendanceRecord.Status.choices}
        counted = sum(totals.values())
        attended = totals[AttendanceRecord.Status.PRESENT] + totals[AttendanceRecord.Status.LATE]
        return Response({
            "total_sessions": counted, "present": totals["present"], "absent": totals["absent"],
            "late": totals["late"], "excused": totals["excused"],
            "attendance_percentage": round(attended * 100 / counted, 2) if counted else 0,
            "history": [{"date": row.session.session_date, "title": row.session.title,
                         "scope": row.session.scope, "status": row.status,
                         "target": row.session.section.name if row.session.section_id else row.session.course_offering.course.title}
                        for row in qs[:100]],
        })
