import hashlib
import json
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.utils import timezone
from .models import LiveQuizConnectionTicket, LiveQuizSession


class LiveQuizConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        ticket_value = self.scope["url_route"]["kwargs"]["ticket"]
        ticket = await self.get_ticket(ticket_value)
        if not ticket:
            await self.close(code=4401)
            return
        self.user_id, self.institution_id, self.session_id = ticket
        self.group_name = f"livequiz_{self.session_id.hex}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        await self.send_json({"type": "connected", "session_id": str(self.session_id)})

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def livequiz_event(self, event):
        await self.send_json(event["payload"])

    @database_sync_to_async
    def get_ticket(self, raw):
        digest = hashlib.sha256(raw.encode()).hexdigest()
        ticket = LiveQuizConnectionTicket.objects.select_related(
            "session__assessment", "user"
        ).filter(token_hash=digest, expires_at__gt=timezone.now(), used_at__isnull=True).first()
        if not ticket or not ticket.session.is_active or ticket.session.status == LiveQuizSession.Status.ENDED:
            return None
        from accounts.models import Membership
        membership = Membership.objects.filter(
            user=ticket.user, institution=ticket.session.assessment.institution,
            is_active=True, institution__is_active=True
        ).exists()
        if not membership:
            return None
        ticket.used_at = timezone.now()
        ticket.save(update_fields=["used_at"])
        return (ticket.user_id, ticket.session.assessment.institution_id, ticket.session_id)
