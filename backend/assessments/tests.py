from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase
from accounts.models import Membership
from institutions.models import Institution
from schools.models import Subject
from question_bank.models import Question, QuestionOption
from .models import Assessment, AssessmentAttempt

User = get_user_model()


class AssessmentApiTests(APITestCase):
    def setUp(self):
        self.institution = Institution.objects.create(
            name="Assessment School", slug="assessment-school", institution_type="school"
        )
        self.teacher = User.objects.create_user(email="teacher@assessment.test", password="Strong-Password-2026!")
        self.student = User.objects.create_user(email="student@assessment.test", password="Strong-Password-2026!")
        Membership.objects.create(user=self.teacher, institution=self.institution, role=Membership.Role.TEACHER)
        Membership.objects.create(user=self.student, institution=self.institution, role=Membership.Role.STUDENT)
        self.subject = Subject.objects.create(institution=self.institution, name="Maths", code="MATH")
        self.question = Question.objects.create(
            institution=self.institution, scope="school", question_type="single_choice",
            prompt="2 + 2 = ?", subject=self.subject, created_by=self.teacher,
        )
        self.correct = QuestionOption.objects.create(question=self.question, text="4", is_correct=True, position=0)
        QuestionOption.objects.create(question=self.question, text="5", is_correct=False, position=1)
        self.assessment = Assessment.objects.create(
            institution=self.institution, scope="school", title="Basic Maths", created_by=self.teacher,
            is_published=True,
        )
        from .models import AssessmentQuestion
        AssessmentQuestion.objects.create(assessment=self.assessment, question=self.question, position=0, marks=2)
        self._authenticate(self.teacher, "teacher")

    def _authenticate(self, user, role):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.key}", HTTP_X_INSTITUTION_SLUG="assessment-school")

    def test_teacher_can_create_assessment_from_tenant_questions(self):
        self.assessment.is_published = False
        self.assessment.save()
        response = self.client.post("/api/assessments/", {
            "scope": "school", "title": "Unit Test", "duration_minutes": 20,
            "question_ids": [str(self.question.id)],
        }, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(Assessment.objects.filter(title="Unit Test").count(), 1)

    def test_student_sees_published_assessment_without_answer_key(self):
        self._authenticate(self.student, "student")
        response = self.client.get("/api/assessments/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertNotIn("is_correct", str(response.data))
        self.assertNotIn("explanation", str(response.data))

    def test_student_can_start_and_submit_and_receive_score(self):
        self._authenticate(self.student, "student")
        started = self.client.post(f"/api/assessments/{self.assessment.id}/start/", {}, format="json")
        self.assertEqual(started.status_code, 200, started.data)
        self.assertEqual(started.data["questions"][0]["options"][0]["text"], "4")
        self.assertNotIn("is_correct", str(started.data))
        attempt_id = started.data["attempt"]["id"]
        submitted = self.client.post(f"/api/assessment-attempts/{attempt_id}/submit/", {
            "answers": [{"question_id": str(self.question.id), "selected_option_ids": [str(self.correct.id)]}]
        }, format="json")
        self.assertEqual(submitted.status_code, 200, submitted.data)
        self.assertEqual(str(submitted.data["score"]), "2.00")
        self.assertEqual(AssessmentAttempt.objects.get(id=attempt_id).status, "submitted")

    def test_teacher_can_manually_grade_short_answer(self):
        from .models import AssessmentQuestion, AttemptAnswer
        short = Question.objects.create(
            institution=self.institution, scope="school", question_type=Question.Type.SHORT_ANSWER,
            prompt="Explain addition.", subject=self.subject, created_by=self.teacher,
        )
        AssessmentQuestion.objects.create(assessment=self.assessment, question=short, position=1, marks=5)
        self._authenticate(self.student, "student")
        started = self.client.post(f"/api/assessments/{self.assessment.id}/start/", {}, format="json")
        attempt_id = started.data["attempt"]["id"]
        submitted = self.client.post(f"/api/assessment-attempts/{attempt_id}/submit/", {
            "answers": [
                {"question_id": str(self.question.id), "selected_option_ids": [str(self.correct.id)]},
                {"question_id": str(short.id), "answer_text": "Combining two quantities."},
            ]
        }, format="json")
        self.assertEqual(submitted.status_code, 200, submitted.data)
        self.assertTrue(submitted.data["needs_manual_review"])
        self._authenticate(self.teacher, "teacher")
        review = self.client.get(f"/api/assessment-attempts/{attempt_id}/review/")
        self.assertEqual(review.status_code, 200, review.data)
        manual = next(row for row in review.data if row["question_id"] == str(short.id))
        graded = self.client.post(f"/api/assessment-attempts/{attempt_id}/review/", {
            "answers": [{"answer_id": manual["id"], "awarded_marks": "4.00"}]
        }, format="json")
        self.assertEqual(graded.status_code, 200, graded.data)
        self.assertFalse(graded.data["needs_manual_review"])
        self.assertEqual(str(graded.data["score"]), "6.00")
        self.assertEqual(AttemptAnswer.objects.get(id=manual["id"]).is_correct, False)

    def test_student_cannot_review_assessment_attempt(self):
        self._authenticate(self.student, "student")
        started = self.client.post(f"/api/assessments/{self.assessment.id}/start/", {}, format="json")
        attempt_id = started.data["attempt"]["id"]
        self.client.post(f"/api/assessment-attempts/{attempt_id}/submit/", {
            "answers": [{"question_id": str(self.question.id), "selected_option_ids": [str(self.correct.id)]}]
        }, format="json")
        response = self.client.get(f"/api/assessment-attempts/{attempt_id}/review/")
        self.assertEqual(response.status_code, 403)

    def test_student_cannot_start_unpublished_assessment(self):
        self.assessment.is_published = False
        self.assessment.save()
        self._authenticate(self.student, "student")
        response = self.client.post(f"/api/assessments/{self.assessment.id}/start/", {}, format="json")
        self.assertEqual(response.status_code, 404)

    def test_assessment_questions_cannot_cross_tenant(self):
        other = Institution.objects.create(name="Other School", slug="other-school", institution_type="school")
        foreign = Question.objects.create(
            institution=other, scope="school", question_type="short_answer",
            prompt="Foreign question", created_by=self.teacher,
        )
        response = self.client.post("/api/assessments/", {
            "scope": "school", "title": "Invalid", "question_ids": [str(foreign.id)],
        }, format="json")
        self.assertEqual(response.status_code, 400)


class LiveQuizApiTests(AssessmentApiTests):
    def test_teacher_can_create_and_start_live_quiz_and_student_can_join_and_answer(self):
        from .models import LiveQuizSession, LiveQuizAnswer
        self.assessment.is_published = True
        self.assessment.save(update_fields=["is_published"])
        created = self.client.post("/api/live-sessions/", {
            "assessment_id": str(self.assessment.id)
        }, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        session_id = created.data["id"]
        started = self.client.post(f"/api/live-sessions/{session_id}/start/", {}, format="json")
        self.assertEqual(started.status_code, 200, started.data)
        self._authenticate(self.student, "student")
        joined = self.client.post("/api/live-sessions/join/", {
            "join_code": created.data["join_code"]
        }, format="json")
        self.assertEqual(joined.status_code, 200, joined.data)
        self.assertIn("websocket_ticket", joined.data)
        answered = self.client.post(f"/api/live-sessions/{session_id}/answer/", {
            "question_id": str(self.question.id),
            "selected_option_ids": [str(self.correct.id)],
        }, format="json")
        self.assertEqual(answered.status_code, 200, answered.data)
        self.assertTrue(answered.data["accepted"])
        self.assertEqual(LiveQuizAnswer.objects.count(), 1)
        board = self.client.get(f"/api/live-sessions/{session_id}/leaderboard/")
        self.assertEqual(board.status_code, 200)
        self.assertEqual(board.data[0]["score"], "2.00")

    def test_student_cannot_create_live_quiz(self):
        self._authenticate(self.student, "student")
        response = self.client.post("/api/live-sessions/", {
            "assessment_id": str(self.assessment.id)
        }, format="json")
        self.assertEqual(response.status_code, 403)

    def test_student_cannot_join_waiting_session(self):
        from .models import LiveQuizSession
        session = LiveQuizSession.objects.create(
            assessment=self.assessment, created_by=self.teacher, join_code="A1B2C3"
        )
        self._authenticate(self.student, "student")
        response = self.client.post("/api/live-sessions/join/", {
            "join_code": session.join_code
        }, format="json")
        self.assertEqual(response.status_code, 400)


    def test_pause_and_resume_preserve_remaining_time(self):
        from django.utils import timezone
        from datetime import timedelta
        self.assessment.is_published = True
        self.assessment.save(update_fields=["is_published"])
        created = self.client.post("/api/live-sessions/", {
            "assessment_id": str(self.assessment.id)
        }, format="json")
        session_id = created.data["id"]
        self.client.post(f"/api/live-sessions/{session_id}/start/", {}, format="json")
        session = __import__("assessments.models", fromlist=["LiveQuizSession"]).LiveQuizSession.objects.get(id=session_id)
        original_end = session.ends_at
        paused = self.client.post(f"/api/live-sessions/{session_id}/pause/", {}, format="json")
        self.assertEqual(paused.status_code, 200, paused.data)
        session.refresh_from_db()
        self.assertEqual(session.status, "paused")
        self.assertIsNotNone(session.remaining_seconds)
        resumed = self.client.post(f"/api/live-sessions/{session_id}/resume/", {}, format="json")
        self.assertEqual(resumed.status_code, 200, resumed.data)
        session.refresh_from_db()
        self.assertEqual(session.status, "live")
        self.assertIsNone(session.remaining_seconds)
        self.assertGreater(session.ends_at, timezone.now())
        self.assertLessEqual(session.ends_at, original_end + timedelta(seconds=2))
