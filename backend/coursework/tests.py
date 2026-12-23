import tempfile
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase
from institutions.models import Institution
from accounts.models import Membership
from schools.models import AcademicYear, SchoolClass, Section, Subject, Teacher, Student, ClassSubject, StudentEnrollment
from syllabi.models import SyllabusDocument
from .models import Assignment, AssignmentSubmission

User = get_user_model()


class CourseworkApiTests(APITestCase):
    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        override = override_settings(MEDIA_ROOT=self.media_dir.name)
        override.enable()
        self.addCleanup(override.disable)
        self.addCleanup(self.media_dir.cleanup)
        self.institution = Institution.objects.create(name="Coursework School", slug="coursework-school", institution_type="school")
        self.teacher_user = User.objects.create_user(email="teacher@coursework.test", password="Strong-password-2026")
        self.student_user = User.objects.create_user(email="student@coursework.test", password="Strong-password-2026")
        Membership.objects.create(user=self.teacher_user, institution=self.institution, role=Membership.Role.TEACHER)
        Membership.objects.create(user=self.student_user, institution=self.institution, role=Membership.Role.STUDENT)
        self.teacher = Teacher.objects.create(institution=self.institution, user=self.teacher_user, employee_code="T-01")
        self.school_class = SchoolClass.objects.create(institution=self.institution, name="Grade 8", code="grade-8")
        self.section = Section.objects.create(institution=self.institution, school_class=self.school_class, name="A")
        self.subject = Subject.objects.create(institution=self.institution, name="Science", code="science")
        self.class_subject = ClassSubject.objects.create(institution=self.institution, school_class=self.school_class, subject=self.subject, teacher=self.teacher)
        self.year = AcademicYear.objects.create(institution=self.institution, name="2026-27", start_date="2026-06-01", end_date="2027-04-30", is_current=True)
        self.student = Student.objects.create(institution=self.institution, user=self.student_user, admission_number="S-001")
        StudentEnrollment.objects.create(institution=self.institution, student=self.student, academic_year=self.year, section=self.section, roll_number="1")
        self.syllabus = SyllabusDocument.objects.create(institution=self.institution, title="Science syllabus", target_type="school", academic_year="2026-27", school_class=self.school_class, subject=self.subject, file=SimpleUploadedFile("syllabus.pdf", b"%PDF-test"), original_filename="syllabus.pdf", file_size=9, uploaded_by=self.teacher_user)
        self.assignment = Assignment.objects.create(institution=self.institution, scope="school", title="Unit I coursework", instructions="Submit a PDF.", syllabus_document=self.syllabus, syllabus_unit="Unit I", syllabus_topic="Introduction", section=self.section, class_subject=self.class_subject, due_at=timezone.now()+timedelta(days=2), max_marks=100, created_by=self.teacher_user)
        self.teacher_token = Token.objects.create(user=self.teacher_user)
        self.student_token = Token.objects.create(user=self.student_user)

    def authenticate(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.key}", HTTP_X_INSTITUTION_SLUG=self.institution.slug)

    def test_student_can_submit_and_teacher_can_grade_assigned_coursework(self):
        self.authenticate(self.student_token)
        listed = self.client.get("/api/coursework/assignments/")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.data), 1)
        submitted = self.client.post(f"/api/coursework/assignments/{self.assignment.pk}/submit/", {"file": SimpleUploadedFile("answer.pdf", b"%PDF-answer")}, format="multipart")
        self.assertEqual(submitted.status_code, 201)
        self.assertEqual(submitted.data["original_filename"], "answer.pdf")
        submission_id = submitted.data["id"]
        self.authenticate(self.teacher_token)
        graded = self.client.post(f"/api/coursework/submissions/{submission_id}/grade/", {"marks_awarded": "85", "feedback": "Good work."}, format="json")
        self.assertEqual(graded.status_code, 200)
        self.assertEqual(graded.data["status"], "graded")
        self.assertEqual(str(graded.data["marks_awarded"]), "85.00")

    def test_student_cannot_submit_coursework_for_another_tenant(self):
        other = Institution.objects.create(name="Other School", slug="other-coursework", institution_type="school")
        other_user = User.objects.create_user(email="other@coursework.test", password="Strong-password-2026")
        Membership.objects.create(user=other_user, institution=other, role=Membership.Role.STUDENT)
        token = Token.objects.create(user=other_user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.key}", HTTP_X_INSTITUTION_SLUG=other.slug)
        response = self.client.get(f"/api/coursework/assignments/{self.assignment.pk}/")
        self.assertEqual(response.status_code, 404)
