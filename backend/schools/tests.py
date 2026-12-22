from datetime import date
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework.authtoken.models import Token
from institutions.models import Institution
from accounts.models import Membership
from .models import AcademicYear, SchoolClass, Section, Subject

User = get_user_model()


class SchoolTenantApiTests(APITestCase):
    def setUp(self):
        self.institution = Institution.objects.create(name="Green Valley School", slug="green-valley", institution_type="school")
        self.other = Institution.objects.create(name="Blue Hill School", slug="blue-hill", institution_type="school")
        self.user = User.objects.create_user(email="admin@greenvalley.edu", password="A-Strong-Password-2026!")
        Membership.objects.create(user=self.user, institution=self.institution, role=Membership.Role.INSTITUTION_ADMIN)
        token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.key}", HTTP_X_INSTITUTION_SLUG="green-valley")

    def test_class_creation_is_scoped_to_current_institution(self):
        response = self.client.post("/api/school/classes/", {"name": "Grade 6", "code": "grade-6", "sort_order": 6}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["name"], "Grade 6")
        self.assertEqual(SchoolClass.objects.get(code="grade-6").institution, self.institution)

    def test_list_does_not_expose_other_institution_records(self):
        SchoolClass.objects.create(institution=self.other, name="Grade 12", code="grade-12")
        SchoolClass.objects.create(institution=self.institution, name="Grade 5", code="grade-5")
        response = self.client.get("/api/school/classes/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["code"] for item in response.data["results"]], ["grade-5"])

    def test_section_cannot_reference_another_institutions_class(self):
        foreign_class = SchoolClass.objects.create(institution=self.other, name="Grade 10", code="grade-10")
        response = self.client.post("/api/school/sections/", {"school_class": str(foreign_class.id), "name": "A", "capacity": 35}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_academic_year_and_subject_creation(self):
        year = self.client.post("/api/school/academic-years/", {"name": "2026-2027", "start_date": "2026-06-01", "end_date": "2027-04-30", "is_current": True}, format="json")
        subject = self.client.post("/api/school/subjects/", {"name": "Mathematics", "code": "maths"}, format="json")
        self.assertEqual(year.status_code, 201)
        self.assertEqual(subject.status_code, 201)
