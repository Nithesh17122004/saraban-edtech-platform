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
