from datetime import date
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework.authtoken.models import Token
from institutions.models import Institution
from accounts.models import Membership
from schools.models import AcademicYear, SchoolClass, Section, Student, StudentEnrollment
from .models import AttendanceSession, AttendanceRecord

User = get_user_model()


class AttendanceApiTests(APITestCase):
    def setUp(self):
        self.institution = Institution.objects.create(name="Attendance School", slug="attendance-school", institution_type="school")
        self.admin = User.objects.create_user(email="admin@attendance.test", password="Strong-password-2026")
        Membership.objects.create(user=self.admin, institution=self.institution, role=Membership.Role.INSTITUTION_ADMIN)
        self.student_user = User.objects.create_user(email="student@attendance.test", password="Strong-password-2026")
        Membership.objects.create(user=self.student_user, institution=self.institution, role=Membership.Role.STUDENT)
        self.year = AcademicYear.objects.create(institution=self.institution, name="2026-27", start_date=date(2026, 6, 1), end_date=date(2027, 4, 30), is_current=True)
        school_class = SchoolClass.objects.create(institution=self.institution, name="Grade 8", code="grade-8")
        self.section = Section.objects.create(institution=self.institution, school_class=school_class, name="A")
        student = Student.objects.create(institution=self.institution, user=self.student_user, admission_number="A-001")
        StudentEnrollment.objects.create(institution=self.institution, student=student, academic_year=self.year, section=self.section, roll_number="1")
        token = Token.objects.create(user=self.admin)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.key}", HTTP_X_INSTITUTION_SLUG="attendance-school")

    def test_staff_can_create_and_mark_attendance(self):
        response = self.client.post("/api/attendance/sessions/", {"scope": "school", "session_date": "2026-12-23", "title": "Morning register", "section": str(self.section.id)}, format="json")
        self.assertEqual(response.status_code, 201)
        session_id = response.data["id"]
        marked = self.client.post(f"/api/attendance/sessions/{session_id}/mark/", {"records": [{"student_id": str(self.student_user.id), "status": "present"}]}, format="json")
        self.assertEqual(marked.status_code, 200)
        self.assertEqual(AttendanceRecord.objects.get().status, "present")

    def test_student_cannot_mark_attendance(self):
        token = Token.objects.create(user=self.student_user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.key}", HTTP_X_INSTITUTION_SLUG="attendance-school")
        response = self.client.post("/api/attendance/sessions/", {"scope": "school", "session_date": "2026-12-23", "section": str(self.section.id)}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_attendance_is_tenant_scoped(self):
        other = Institution.objects.create(name="Other School", slug="other-school", institution_type="school")
        foreign_class = SchoolClass.objects.create(institution=other, name="Grade 9", code="grade-9")
        foreign_section = Section.objects.create(institution=other, school_class=foreign_class, name="A")
        response = self.client.post("/api/attendance/sessions/", {"scope": "school", "session_date": "2026-12-23", "section": str(foreign_section.id)}, format="json")
        self.assertEqual(response.status_code, 400)
