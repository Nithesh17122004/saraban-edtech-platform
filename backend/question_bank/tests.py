from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase
from institutions.models import Institution
from accounts.models import Membership
from schools.models import Subject
from .models import Question, QuestionOption

User = get_user_model()


class QuestionBankApiTests(APITestCase):
    def setUp(self):
        self.institution = Institution.objects.create(
            name="North Star School", slug="north-star", institution_type="school"
        )
        self.other = Institution.objects.create(
            name="South Star School", slug="south-star", institution_type="school"
        )
        self.user = User.objects.create_user(
            email="teacher@northstar.edu", password="A-Strong-Password-2026!"
        )
        Membership.objects.create(
            user=self.user, institution=self.institution, role=Membership.Role.TEACHER
        )
        token = Token.objects.create(user=self.user)
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {token.key}",
            HTTP_X_INSTITUTION_SLUG="north-star",
        )
        self.subject = Subject.objects.create(
            institution=self.institution, name="Mathematics", code="maths"
        )

    def question_payload(self, **overrides):
        payload = {
            "scope": "school",
            "question_type": "single_choice",
            "prompt": "What is 7 × 8?",
            "explanation": "Seven groups of eight make fifty-six.",
            "subject": str(self.subject.id),
            "difficulty": "easy",
            "marks": "2.00",
            "tags": ["multiplication", "grade-5"],
            "options": [
                {"text": "54", "is_correct": False, "position": 0},
                {"text": "56", "is_correct": True, "position": 1},
                {"text": "64", "is_correct": False, "position": 2},
            ],
        }
        payload.update(overrides)
        return payload

    def test_teacher_can_create_and_list_question_with_options(self):
        created = self.client.post(
            "/api/question-bank/questions/", self.question_payload(), format="json"
        )
        self.assertEqual(created.status_code, 201, created.data)
        question = Question.objects.get()
        self.assertEqual(question.institution, self.institution)
        self.assertEqual(question.created_by, self.user)
        self.assertEqual(question.options.count(), 3)
        self.assertEqual(question.options.filter(is_correct=True).count(), 1)

        listed = self.client.get("/api/question-bank/questions/")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.data), 1)
        self.assertEqual(listed.data[0]["prompt"], "What is 7 × 8?")

    def test_single_choice_requires_exactly_one_correct_option(self):
        payload = self.question_payload()
        payload["options"][0]["is_correct"] = True
        created = self.client.post("/api/question-bank/questions/", payload, format="json")
        self.assertEqual(created.status_code, 400)
        self.assertEqual(Question.objects.count(), 0)

    def test_question_cannot_reference_another_institutions_subject(self):
        foreign_subject = Subject.objects.create(
            institution=self.other, name="Physics", code="physics"
        )
        created = self.client.post(
            "/api/question-bank/questions/",
            self.question_payload(subject=str(foreign_subject.id)),
            format="json",
        )
        self.assertEqual(created.status_code, 400)
        self.assertEqual(Question.objects.count(), 0)

    def test_short_answer_question_does_not_accept_options(self):
        payload = self.question_payload(
            question_type="short_answer",
            options=[{"text": "56", "is_correct": True, "position": 0}],
        )
        created = self.client.post("/api/question-bank/questions/", payload, format="json")
        self.assertEqual(created.status_code, 400)

    def test_student_cannot_read_answer_key_from_question_bank(self):
        student = User.objects.create_user(
            email="student@northstar.edu", password="A-Strong-Password-2026!"
        )
        Membership.objects.create(
            user=student, institution=self.institution, role=Membership.Role.STUDENT
        )
        token = Token.objects.create(user=student)
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {token.key}",
            HTTP_X_INSTITUTION_SLUG="north-star",
        )
        response = self.client.get("/api/question-bank/questions/")
        self.assertEqual(response.status_code, 403)
