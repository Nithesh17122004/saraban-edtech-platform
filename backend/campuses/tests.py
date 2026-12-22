from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework.authtoken.models import Token
from institutions.models import Institution
from accounts.models import Membership
from .models import Department, Programme, Course

User = get_user_model()


class CampusTenantApiTests(APITestCase):
    def setUp(self):
        self.institution = Institution.objects.create(name="Kaveri Arts College", slug="kaveri-college", institution_type="college")
        self.other = Institution.objects.create(name="River University", slug="river-university", institution_type="university")
        self.user = User.objects.create_user(email="admin@kaveri.edu", password="A-Strong-Password-2026!")
        Membership.objects.create(user=self.user, institution=self.institution, role=Membership.Role.INSTITUTION_ADMIN)
        token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.key}", HTTP_X_INSTITUTION_SLUG="kaveri-college")

    def test_department_and_course_creation_are_tenant_scoped(self):
        department = self.client.post("/api/campus/departments/", {"name": "Computer Science", "code": "cse"}, format="json")
        course = self.client.post("/api/campus/courses/", {"title": "Database Systems", "code": "cs204", "credits": "4.0"}, format="json")
        self.assertEqual(department.status_code, 201)
        self.assertEqual(course.status_code, 201)
        self.assertEqual(Department.objects.get(code="cse").institution, self.institution)
        self.assertEqual(Course.objects.get(code="cs204").institution, self.institution)

    def test_foreign_department_cannot_be_used_for_programme(self):
        foreign_department = Department.objects.create(institution=self.other, name="Engineering", code="eng")
        response = self.client.post(
            "/api/campus/programmes/",
            {"department": str(foreign_department.id), "name": "B.Tech CSE", "code": "btech-cse", "award_type": "ug", "duration_semesters": 8},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_campus_list_hides_other_institution_records(self):
        Department.objects.create(institution=self.other, name="Physics", code="phy")
        Department.objects.create(institution=self.institution, name="Mathematics", code="math")
        response = self.client.get("/api/campus/departments/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["code"] for item in response.data], ["math"])
