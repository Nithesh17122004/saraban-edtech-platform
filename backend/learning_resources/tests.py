import tempfile
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase
from institutions.models import Institution
from accounts.models import Membership
from schools.models import SchoolClass, Section, Subject, Teacher, Student, ClassSubject, AcademicYear, StudentEnrollment
from .models import LearningResource

User = get_user_model()


class LearningResourceApiTests(APITestCase):
    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        override = override_settings(MEDIA_ROOT=self.media_dir.name)
        override.enable()
        self.addCleanup(override.disable)
        self.addCleanup(self.media_dir.cleanup)
        self.institution = Institution.objects.create(name="Resources School", slug="resources-school", institution_type="school")
        self.teacher_user = User.objects.create_user(email="teacher@resources.test", password="Strong-password-2026")
        self.student_user = User.objects.create_user(email="student@resources.test", password="Strong-password-2026")
        Membership.objects.create(user=self.teacher_user, institution=self.institution, role=Membership.Role.TEACHER)
        Membership.objects.create(user=self.student_user, institution=self.institution, role=Membership.Role.STUDENT)
        teacher = Teacher.objects.create(institution=self.institution, user=self.teacher_user, employee_code="T-01")
        school_class = SchoolClass.objects.create(institution=self.institution, name="Grade 9", code="grade-9")
        section = Section.objects.create(institution=self.institution, school_class=school_class, name="B")
        subject = Subject.objects.create(institution=self.institution, name="Mathematics", code="maths")
        class_subject = ClassSubject.objects.create(institution=self.institution, school_class=school_class, subject=subject, teacher=teacher)
        year = AcademicYear.objects.create(institution=self.institution, name="2026-27", start_date="2026-06-01", end_date="2027-04-30", is_current=True)
        student = Student.objects.create(institution=self.institution, user=self.student_user, admission_number="S-009")
        StudentEnrollment.objects.create(institution=self.institution, student=student, academic_year=year, section=section, roll_number="9")
        self.resource = LearningResource.objects.create(institution=self.institution, scope="school", title="Algebra notes", description="Unit notes", resource_type="file", file=SimpleUploadedFile("algebra.pdf", b"%PDF-algebra"), original_filename="algebra.pdf", section=section, class_subject=class_subject, uploaded_by=self.teacher_user, is_published=True)
        self.teacher_token = Token.objects.create(user=self.teacher_user)
        self.student_token = Token.objects.create(user=self.student_user)

    def authenticate(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.key}", HTTP_X_INSTITUTION_SLUG=self.institution.slug)

    def test_enrolled_student_can_list_and_download_published_resource(self):
        self.authenticate(self.student_token)
        response = self.client.get("/api/learning-resources/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["file_name"], "algebra.pdf")
        download = self.client.get(response.data[0]["download_url"])
        self.assertEqual(download.status_code, 200)
        self.assertEqual(download["Content-Type"], "application/pdf")

    def test_teacher_can_publish_external_link_resource(self):
        self.authenticate(self.teacher_token)
        response = self.client.post("/api/learning-resources/", {"scope": "school", "title": "Reference video", "resource_type": "link", "external_url": "https://example.com/lesson", "section": str(self.resource.section_id), "class_subject": str(self.resource.class_subject_id), "is_published": True}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["external_url"], "https://example.com/lesson")
