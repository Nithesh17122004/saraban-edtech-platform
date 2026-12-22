import hashlib
import secrets
from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from rest_framework.exceptions import PermissionDenied, ValidationError
from accounts.models import Membership
from .models import LiveQuizSession, LiveQuizParticipant, LiveQuizConnectionTicket


def is_staff(request):
    return request.membership.role in (Membership.Role.INSTITUTION_ADMIN, Membership.Role.TEACHER)


def notify(session, payload):
    layer = get_channel_layer()
    if layer:
        async_to_sync(layer.group_send)(
            f"livequiz_{session.id.hex}", {"type": "livequiz.event", "payload": payload}
        )


def create_connection_ticket(session, user):
    raw = secrets.token_urlsafe(36)
    LiveQuizConnectionTicket.objects.create(
        session=session, user=user, token_hash=hashlib.sha256(raw.encode()).hexdigest(),
        expires_at=timezone.now() + timedelta(minutes=2),
    )
    return raw


def join_session(session, user):
    if not session.is_active or session.status != LiveQuizSession.Status.LIVE:
        raise ValidationError("This live quiz is not accepting participants.")
    participant, _ = LiveQuizParticipant.objects.get_or_create(session=session, user=user)
    return participant


def submit_live_answer(session, user, question_id, selected_option_ids):
    from question_bank.models import Question
    from .models import LiveQuizAnswer
    if session.status != LiveQuizSession.Status.LIVE:
        raise ValidationError("The live quiz is not accepting answers.")
    if timezone.now() > session.ends_at:
        raise ValidationError("The live quiz time has expired.")
    item = session.assessment.items.select_related("question").prefetch_related("question__options").filter(
        question_id=question_id
    ).first()
    if not item:
        raise ValidationError("Question does not belong to this live quiz.")
    if item.question.question_type not in (
        Question.Type.SINGLE_CHOICE, Question.Type.MULTIPLE_CHOICE, Question.Type.TRUE_FALSE
    ):
        raise ValidationError("Live quiz currently supports objective questions only.")
    valid = {str(option.id) for option in item.question.options.all()}
    selected = [str(value) for value in selected_option_ids]
    if len(selected) != len(set(selected)) or any(value not in valid for value in selected):
        raise ValidationError("One or more selected options are invalid.")
    correct = {str(option.id) for option in item.question.options.all() if option.is_correct}
    is_correct = set(selected) == correct
    with transaction.atomic():
        participant = LiveQuizParticipant.objects.select_for_update().get(session=session, user=user)
        answer, created = LiveQuizAnswer.objects.update_or_create(
            participant=participant, question=item.question,
            defaults={"selected_option_ids": selected, "is_correct": is_correct,
                      "awarded_marks": item.marks if is_correct else 0,
                      "answered_at": timezone.now()},
        )
        participant.score = sum((a.awarded_marks for a in participant.answers.all()), 0)
        participant.save(update_fields=["score", "updated_at"])
    leaderboard = [{
        "rank": index, "participant": participant.user.get_full_name() or participant.user.email,
        "score": str(participant.score),
    } for index, participant in enumerate(
        session.participants.select_related("user").order_by("-score", "joined_at"), start=1
    )]
    notify(session, {"type": "leaderboard_updated", "participant_count": len(leaderboard), "leaderboard": leaderboard})
    return answer
