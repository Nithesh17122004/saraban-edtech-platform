from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from rest_framework.authtoken.models import Token
from institutions.models import Institution
from accounts.models import Membership

User = get_user_model()


class AuthenticationAndTenantTests(APITestCase):
    def setUp(self):
        self.payload = {
            "institution_name": "North Star School",
            "institution_slug": "north-star-school",
            "institution_type": "school",
            "admin_name": "Asha Kumar",
            "email": "asha@example.edu",
            "password": "A-Strong-Password-2026!",
        }

    def test_institution_registration_creates_hashed_user_and_admin_membership(self):
        response = self.client.post("/api/auth/register-institution/", self.payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email="asha@example.edu")
        self.assertTrue(user.check_password(self.payload["password"]))
        self.assertNotEqual(user.password, self.payload["password"])
        membership = Membership.objects.get(user=user)
        self.assertEqual(membership.role, Membership.Role.INSTITUTION_ADMIN)
        self.assertEqual(response.data["user"]["memberships"][0]["institution_slug"], "north-star-school")

    def test_login_and_authenticated_profile(self):
        user = User.objects.create_user(email="asha@example.edu", password=self.payload["password"])
        response = self.client.post("/api/auth/login/", {"email": user.email, "password": self.payload["password"]}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['token']}")
        profile = self.client.get("/api/auth/me/")
        self.assertEqual(profile.status_code, status.HTTP_200_OK)
        self.assertEqual(profile.data["email"], user.email)

    def test_tenant_context_requires_membership_in_requested_institution(self):
        user = User.objects.create_user(email="asha@example.edu", password=self.payload["password"])
        institution = Institution.objects.create(name="North Star School", slug="north-star-school", institution_type="school")
        Membership.objects.create(user=user, institution=institution, role=Membership.Role.INSTITUTION_ADMIN)
        token = Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.key}", HTTP_X_INSTITUTION_SLUG="north-star-school")
        allowed = self.client.get("/api/auth/institution-context/")
        self.assertEqual(allowed.status_code, status.HTTP_200_OK)
        self.assertEqual(allowed.data["institution"]["slug"], "north-star-school")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.key}", HTTP_X_INSTITUTION_SLUG="another-school")
        denied = self.client.get("/api/auth/institution-context/")
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)
