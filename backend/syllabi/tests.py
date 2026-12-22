import tempfile
from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from institutions.models import Institution
from accounts.models import Membership
from schools.models import SchoolClass, Subject
from .models import SyllabusDocument

User = get_user_model()


class SyllabusApiTests(APITestCase):
    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.settings_override = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)
        self.addCleanup(self.media_dir.cleanup)

        self.institution = Institution.objects.create(name="Sunrise School", slug="sunrise-school", institution_type="school")
        self.user = User.objects.create_user(email="teacher@sunrise.edu", password="A-Strong-Password-2026!")
        Membership.objects.create(user=self.user, institution=self.institution, role=Membership.Role.TEACHER)
        token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.key}", HTTP_X_INSTITUTION_SLUG="sunrise-school")
        self.school_class = SchoolClass.objects.create(institution=self.institution, name="Grade 8", code="grade-8")
        self.subject = Subject.objects.create(institution=self.institution, name="Science", code="science")

    def pdf_upload(self, name="science-syllabus.pdf", content=b"%PDF-1.4\n% test PDF data"):
        return SimpleUploadedFile(name, content, content_type="application/pdf")

    def test_teacher_can_upload_and_download_mapped_pdf(self):
        response = self.client.post("/api/syllabi/documents/", {
            "title": "Grade 8 Science Syllabus",
            "description": "Term syllabus",
            "target_type": "school",
            "academic_year": "2026-2027",
            "is_active": False,  # Client input must not override server-managed lifecycle state.
            "school_class": str(self.school_class.id),
            "subject": str(self.subject.id),
            "file": self.pdf_upload(),
        }, format="multipart")
        self.assertEqual(response.status_code, 201)
        document = SyllabusDocument.objects.get()
        self.assertEqual(document.institution, self.institution)
        self.assertEqual(document.uploaded_by, self.user)
        self.assertEqual(document.file_size, len(b"%PDF-1.4\n% test PDF data"))
        self.assertTrue(document.is_active)
        self.assertEqual(
            SyllabusDocument.objects.filter(institution_id=self.institution.pk, is_active=True).count(),
            1,
            "Direct tenant-scoped query should find the uploaded document.",
        )
        self.assertEqual(
            Membership.objects.filter(user=self.user, institution=self.institution, is_active=True, institution__is_active=True).count(),
            1,
            "Expected exactly one active membership for this tenant.",
        )
        list_response = self.client.get("/api/syllabi/documents/")
        self.assertEqual(list_response.status_code, 200, f"List response: {list_response.status_code} {getattr(list_response, 'data', None)}")
        self.assertTrue(any(str(item["id"]) == str(document.pk) for item in list_response.data), f"Uploaded document missing from tenant list: {list_response.data}; document_institution={document.institution_id}; selected_institution={self.institution.pk}; active={document.is_active}")
        detail_url = reverse("syllabus-document-detail", kwargs={"pk": document.pk})
        detail = self.client.get(detail_url)
        self.assertEqual(detail.status_code, 200, f"Detail response: {detail.status_code} {getattr(detail, 'data', None)}")
        download_url = reverse("syllabus-document-download", kwargs={"pk": document.pk})
        download = self.client.get(download_url)
        self.assertEqual(download.status_code, 200, f"Download response: {download.status_code} {getattr(download, 'data', None)}")
        self.assertEqual(download["Content-Type"], "application/pdf")

    def test_rejects_non_pdf_content_even_with_pdf_extension(self):
        response = self.client.post("/api/syllabi/documents/", {
            "title": "Invalid upload",
            "target_type": "school",
            "academic_year": "2026-2027",
            "school_class": str(self.school_class.id),
            "subject": str(self.subject.id),
            "file": self.pdf_upload(content=b"not a PDF"),
        }, format="multipart")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(SyllabusDocument.objects.count(), 0)

    def test_rejects_mapping_from_another_institution(self):
        other = Institution.objects.create(name="West School", slug="west-school", institution_type="school")
        foreign_class = SchoolClass.objects.create(institution=other, name="Grade 8", code="grade-8")
        response = self.client.post("/api/syllabi/documents/", {
            "title": "Foreign class syllabus",
            "target_type": "school",
            "academic_year": "2026-2027",
            "school_class": str(foreign_class.id),
            "subject": str(self.subject.id),
            "file": self.pdf_upload(),
        }, format="multipart")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(SyllabusDocument.objects.count(), 0)
