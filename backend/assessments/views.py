from datetime import timedelta
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from accounts.models import Membership
from accounts.permissions import HasActiveInstitutionMembership
from question_bank.models import Question
from .models import Assessment, AssessmentAttempt, AttemptAnswer
from .serializers import AssessmentSerializer, AssessmentAttemptSerializer


class AssessmentViewSet(viewsets.ModelViewSet):
    serializer_class = AssessmentSerializer
    permission_classes = [HasActiveInstitutionMembership]

    def _is_staff(self):
        return self.request.membership.role in (Membership.Role.INSTITUTION_ADMIN, Membership.Role.TEACHER)

    def get_queryset(self):
        qs = Assessment.objects.filter(institution=self.request.institution).prefetch_related(
            "items__question__options"
        ).select_related("created_by")
        if not self._is_staff():
            qs = qs.filter(is_published=True)
        return qs

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context

    def create(self, request, *args, **kwargs):
        if not self._is_staff():
            raise PermissionDenied("Only institution administrators and teachers can create assessments.")
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        if not self._is_staff():
            raise PermissionDenied("Only institution administrators and teachers can edit assessments.")
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        if not self._is_staff():
            raise PermissionDenied("Only institution administrators and teachers can delete assessments.")
        return super().destroy(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(institution=self.request.institution, created_by=self.request.user)

    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        if not self._is_staff():
            raise PermissionDenied("Only institution administrators and teachers can publish assessments.")
        assessment = self.get_object()
        if not assessment.items.exists():
            raise ValidationError("An assessment must contain at least one question.")
        assessment.is_published = True
        assessment.save(update_fields=("is_published", "updated_at"))
        return Response(self.get_serializer(assessment).data)

    @action(detail=True, methods=["post"])
    def unpublish(self, request, pk=None):
        if not self._is_staff():
            raise PermissionDenied("Only institution administrators and teachers can unpublish assessments.")
        assessment = self.get_object()
        if assessment.attempts.filter(status=AssessmentAttempt.Status.IN_PROGRESS).exists():
            raise ValidationError("An assessment with active attempts cannot be unpublished.")
        assessment.is_published = False
        assessment.save(update_fields=("is_published", "updated_at"))
        return Response(self.get_serializer(assessment).data)

    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        if request.membership.role != Membership.Role.STUDENT:
            raise PermissionDenied("Only student memberships can start an assessment.")
        assessment = self.get_object()
        if not assessment.is_published:
            raise ValidationError("This assessment is not published.")
        with transaction.atomic():
            attempts = assessment.attempts.filter(user=request.user)
            existing = attempts.filter(status=AssessmentAttempt.Status.IN_PROGRESS).first()
            if existing:
                attempt = existing
            else:
                used = attempts.count()
                if used >= assessment.max_attempts:
                    raise ValidationError("No attempts remaining.")
                attempt = AssessmentAttempt.objects.create(
                    assessment=assessment, user=request.user, attempt_number=used + 1,
                    max_score=sum((item.marks for item in assessment.items.all()), Decimal("0")),
                )
        items = assessment.items.select_related("question").prefetch_related("question__options")
        return Response({
            "attempt": AssessmentAttemptSerializer(attempt).data,
            "duration_minutes": assessment.duration_minutes,
            "questions": [{
                "id": str(item.question_id), "prompt": item.question.prompt,
                "question_type": item.question.question_type, "marks": str(item.marks),
                "options": [{"id": str(o.id), "text": o.text, "position": o.position}
                            for o in item.question.options.all()],
            } for item in items],
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=["get"])
    def attempts(self, request, pk=None):
        if not self._is_staff():
            raise PermissionDenied("Only institution staff can view assessment attempts.")
        assessment = self.get_object()
        attempts = assessment.attempts.select_related("user")
        return Response(AssessmentAttemptSerializer(attempts, many=True).data)


class AssessmentAttemptViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AssessmentAttemptSerializer
    permission_classes = [HasActiveInstitutionMembership]

    def get_queryset(self):
        qs = AssessmentAttempt.objects.filter(assessment__institution=self.request.institution).select_related("assessment", "user")
        if self.request.membership.role in (Membership.Role.INSTITUTION_ADMIN, Membership.Role.TEACHER):
            return qs
        return qs.filter(user=self.request.user)

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        attempt = self.get_object()
        if attempt.user_id != request.user.id:
            raise PermissionDenied("You can submit only your own attempt.")
        if attempt.status != AssessmentAttempt.Status.IN_PROGRESS:
            raise ValidationError("This attempt has already been submitted.")
        elapsed = timezone.now() - attempt.started_at
        if elapsed > timedelta(minutes=attempt.assessment.duration_minutes) + timedelta(seconds=30):
            raise ValidationError("The assessment time limit has expired.")
        answers = request.data.get("answers")
        if not isinstance(answers, list):
            raise ValidationError({"answers": "Expected a list of answers."})
        items = {str(item.question_id): item for item in attempt.assessment.items.select_related("question").prefetch_related("question__options")}
        seen = set()
        total = Decimal("0")
        manual = False
        with transaction.atomic():
            for answer in answers:
                if not isinstance(answer, dict):
                    raise ValidationError({"answers": "Each answer must be an object."})
                qid = str(answer.get("question_id", ""))
                if qid not in items or qid in seen:
                    raise ValidationError({"answers": "Answers must reference unique questions in this assessment."})
                seen.add(qid)
                item = items[qid]
                selected = answer.get("selected_option_ids", [])
                text_answer = str(answer.get("answer_text", ""))
                if not isinstance(selected, list):
                    raise ValidationError({"answers": "selected_option_ids must be a list."})
                correct = None
                awarded = Decimal("0")
                if item.question.question_type in (Question.Type.SINGLE_CHOICE, Question.Type.MULTIPLE_CHOICE, Question.Type.TRUE_FALSE):
                    valid_ids = {str(o.id) for o in item.question.options.all()}
                    if any(str(option_id) not in valid_ids for option_id in selected):
                        raise ValidationError({"answers": "An option does not belong to its question."})
                    correct_ids = {str(o.id) for o in item.question.options.all() if o.is_correct}
                    correct = set(map(str, selected)) == correct_ids
                    if correct:
                        awarded = item.marks
                else:
                    manual = True
                AttemptAnswer.objects.create(
                    attempt=attempt, question=item.question, selected_option_ids=list(map(str, selected)),
                    answer_text=text_answer, awarded_marks=awarded, is_correct=correct,
                )
                total += awarded
            attempt.score = total
            attempt.needs_manual_review = manual
            attempt.status = AssessmentAttempt.Status.SUBMITTED
            attempt.submitted_at = timezone.now()
            attempt.save(update_fields=("score", "needs_manual_review", "status", "submitted_at"))
        return Response(AssessmentAttemptSerializer(attempt).data)

    @action(detail=True, methods=["get", "post"])
    def review(self, request, pk=None):
        if request.membership.role not in (Membership.Role.INSTITUTION_ADMIN, Membership.Role.TEACHER):
            raise PermissionDenied("Only institution staff can review assessment answers.")
        attempt = self.get_object()
        if attempt.status != AssessmentAttempt.Status.SUBMITTED:
            raise ValidationError("Only submitted attempts can be reviewed.")
        answers = attempt.answers.select_related("question").all()
        if request.method == "GET":
            item_marks = {str(item.question_id): item.marks for item in attempt.assessment.items.all()}
            return Response([{
                "id": str(answer.id), "question_id": str(answer.question_id),
                "prompt": answer.question.prompt, "question_type": answer.question.question_type,
                "answer_text": answer.answer_text, "selected_option_ids": answer.selected_option_ids,
                "awarded_marks": str(answer.awarded_marks),
                "max_marks": str(item_marks.get(str(answer.question_id), Decimal("0"))),
                "is_correct": answer.is_correct,
            } for answer in answers])
        if not attempt.needs_manual_review:
            raise ValidationError("This attempt does not have answers pending manual review.")
        scores = request.data.get("answers")
        if not isinstance(scores, list) or not scores:
            raise ValidationError({"answers": "Provide a non-empty list of answer scores."})
        by_id = {str(answer.id): answer for answer in answers}
        seen = set()
        with transaction.atomic():
            for row in scores:
                if not isinstance(row, dict):
                    raise ValidationError({"answers": "Each score must be an object."})
                answer_id = str(row.get("answer_id", ""))
                if answer_id not in by_id or answer_id in seen:
                    raise ValidationError({"answers": "Answer IDs must be unique and belong to this attempt."})
                seen.add(answer_id)
                answer = by_id[answer_id]
                if answer.question.question_type != Question.Type.SHORT_ANSWER:
                    raise ValidationError({"answers": "Only short-answer responses can be manually graded."})
                try:
                    awarded = Decimal(str(row.get("awarded_marks")))
                except Exception:
                    raise ValidationError({"answers": "awarded_marks must be a valid number."})
                max_marks = attempt.assessment.items.get(question_id=answer.question_id).marks
                if not awarded.is_finite() or awarded < 0 or awarded > max_marks:
                    raise ValidationError({"answers": f"Marks must be between 0 and {max_marks}."})
                answer.awarded_marks = awarded
                answer.is_correct = awarded == max_marks
                answer.save(update_fields=("awarded_marks", "is_correct"))
            remaining = answers.filter(question__question_type=Question.Type.SHORT_ANSWER).exclude(id__in=seen).exists()
            if remaining:
                raise ValidationError({"answers": "Grade every short-answer response before completing the review."})
            attempt.score = sum((answer.awarded_marks for answer in answers), Decimal("0"))
            attempt.needs_manual_review = False
            attempt.save(update_fields=("score", "needs_manual_review"))
        return Response(AssessmentAttemptSerializer(attempt).data)


from rest_framework import mixins
from rest_framework.viewsets import GenericViewSet
from .models import LiveQuizSession, LiveQuizParticipant
from .live_quiz import create_connection_ticket, is_staff, join_session, notify, submit_live_answer


class LiveQuizSessionViewSet(mixins.ListModelMixin, GenericViewSet):
    permission_classes = [HasActiveInstitutionMembership]

    def get_queryset(self):
        qs = LiveQuizSession.objects.filter(
            assessment__institution=self.request.institution, is_active=True
        ).select_related("assessment", "created_by")
        if is_staff(self.request):
            return qs
        return qs.filter(status=LiveQuizSession.Status.LIVE)

    def list(self, request, *args, **kwargs):
        data = [{
            "id": str(s.id), "assessment_id": str(s.assessment_id),
            "assessment_title": s.assessment.title, "join_code": s.join_code,
            "status": s.status, "participant_count": s.participants.count(),
            "created_at": s.created_at,
        } for s in self.get_queryset()]
        return Response(data)

    def create(self, request, *args, **kwargs):
        if not is_staff(request):
            raise PermissionDenied("Only teachers and institution administrators can create live quizzes.")
        assessment_id = request.data.get("assessment_id")
        assessment = Assessment.objects.filter(
            id=assessment_id, institution=request.institution, is_published=True
        ).first()
        if not assessment:
            raise ValidationError({"assessment_id": "Choose a published assessment in this institution."})
        import secrets
        for _ in range(5):
            code = secrets.token_hex(3).upper()
            if not LiveQuizSession.objects.filter(join_code=code).exists():
                break
        session = LiveQuizSession.objects.create(
            assessment=assessment, created_by=request.user, join_code=code
        )
        return Response(self._session_data(session), status=status.HTTP_201_CREATED)

    def _session_data(self, session):
        return {
            "id": str(session.id), "assessment_id": str(session.assessment_id),
            "assessment_title": session.assessment.title, "join_code": session.join_code,
            "status": session.status, "participant_count": session.participants.count(),
            "started_at": session.started_at, "ends_at": session.ends_at,
        }

    def _get_session(self, request, pk):
        session = LiveQuizSession.objects.select_related("assessment").filter(
            id=pk, assessment__institution=request.institution, is_active=True
        ).first()
        if not session:
            from rest_framework.exceptions import NotFound
            raise NotFound("Live quiz session not found.")
        return session

    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        if not is_staff(request):
            raise PermissionDenied("Only institution staff can start a live quiz.")
        session = self._get_session(request, pk)
        if session.status != LiveQuizSession.Status.WAITING:
            raise ValidationError("Only a waiting session can be started.")
        from datetime import timedelta
        from django.utils import timezone
        session.status = LiveQuizSession.Status.LIVE
        session.started_at = timezone.now()
        session.ends_at = session.started_at + timedelta(minutes=session.assessment.duration_minutes)
        session.save(update_fields=["status", "started_at", "ends_at"])
        notify(session, {"type": "quiz_started", "ends_at": session.ends_at.isoformat()})
        return Response(self._session_data(session))

    @action(detail=True, methods=["post"])
    def pause(self, request, pk=None):
        if not is_staff(request):
            raise PermissionDenied("Only institution staff can pause a live quiz.")
        session = self._get_session(request, pk)
        if session.status != LiveQuizSession.Status.LIVE:
            raise ValidationError("Only a live session can be paused.")
        from django.utils import timezone
        session.remaining_seconds = max(0, int((session.ends_at - timezone.now()).total_seconds())) if session.ends_at else 0
        session.status = LiveQuizSession.Status.PAUSED
        session.save(update_fields=["status", "remaining_seconds"])
        notify(session, {"type": "quiz_paused"})
        return Response(self._session_data(session))

    @action(detail=True, methods=["post"])
    def resume(self, request, pk=None):
        if not is_staff(request):
            raise PermissionDenied("Only institution staff can resume a live quiz.")
        session = self._get_session(request, pk)
        if session.status != LiveQuizSession.Status.PAUSED:
            raise ValidationError("Only a paused session can be resumed.")
        from datetime import timedelta
        from django.utils import timezone
        session.status = LiveQuizSession.Status.LIVE
        if session.remaining_seconds is not None:
            session.ends_at = timezone.now() + timedelta(seconds=session.remaining_seconds)
            session.remaining_seconds = None
        session.save(update_fields=["status", "ends_at", "remaining_seconds"])
        notify(session, {"type": "quiz_resumed", "ends_at": session.ends_at.isoformat() if session.ends_at else None})
        return Response(self._session_data(session))

    @action(detail=True, methods=["post"])
    def end(self, request, pk=None):
        if not is_staff(request):
            raise PermissionDenied("Only institution staff can end a live quiz.")
        session = self._get_session(request, pk)
        if session.status == LiveQuizSession.Status.ENDED:
            raise ValidationError("This live quiz has already ended.")
        from django.utils import timezone
        session.status = LiveQuizSession.Status.ENDED
        session.ended_at = timezone.now()
        session.save(update_fields=["status", "ended_at"])
        notify(session, {"type": "quiz_ended"})
        return Response(self._session_data(session))

    @action(detail=False, methods=["post"])
    def join(self, request):
        if request.membership.role != Membership.Role.STUDENT:
            raise PermissionDenied("Only students can join live quizzes.")
        code = str(request.data.get("join_code", "")).strip().upper()
        session = LiveQuizSession.objects.select_related("assessment").filter(
            join_code=code, assessment__institution=request.institution, is_active=True
        ).first()
        if not session:
            from rest_framework.exceptions import NotFound
            raise NotFound("Live quiz code is invalid.")
        participant = join_session(session, request.user)
        ticket = create_connection_ticket(session, request.user)
        return Response({
            "session": self._session_data(session), "participant_id": str(participant.id),
            "websocket_ticket": ticket,
            "websocket_path": f"/ws/live-quiz/{ticket}/",
            "questions": [{
                "id": str(item.question_id), "prompt": item.question.prompt,
                "question_type": item.question.question_type, "marks": str(item.marks),
                "options": [{"id": str(o.id), "text": o.text, "position": o.position}
                            for o in item.question.options.all()],
            } for item in session.assessment.items.select_related("question").prefetch_related("question__options")],
        })

    @action(detail=True, methods=["post"])
    def ticket(self, request, pk=None):
        session = self._get_session(request, pk)
        if request.membership.role == Membership.Role.STUDENT:
            if not session.participants.filter(user=request.user).exists():
                raise PermissionDenied("Join the quiz before connecting.")
        elif not is_staff(request):
            raise PermissionDenied("This membership cannot connect to the live quiz.")
        ticket = create_connection_ticket(session, request.user)
        return Response({"websocket_ticket": ticket, "websocket_path": f"/ws/live-quiz/{ticket}/"})

    @action(detail=True, methods=["post"])
    def answer(self, request, pk=None):
        if request.membership.role != Membership.Role.STUDENT:
            raise PermissionDenied("Only students can submit live quiz answers.")
        session = self._get_session(request, pk)
        selected = request.data.get("selected_option_ids", [])
        if not isinstance(selected, list):
            raise ValidationError({"selected_option_ids": "Expected a list."})
        if not session.participants.filter(user=request.user).exists():
            raise PermissionDenied("Join the live quiz before answering.")
        answer = submit_live_answer(session, request.user, request.data.get("question_id"), selected)
        return Response({"accepted": True})

    @action(detail=True, methods=["get"])
    def leaderboard(self, request, pk=None):
        session = self._get_session(request, pk)
        rows = session.participants.select_related("user").order_by("-score", "joined_at")
        return Response([{
            "rank": index, "participant": row.user.get_full_name() or row.user.email,
            "score": str(row.score),
        } for index, row in enumerate(rows, start=1)])
