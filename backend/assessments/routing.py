from django.urls import re_path
from .consumers import LiveQuizConsumer

websocket_urlpatterns = [
    re_path(r"^ws/live-quiz/(?P<ticket>[A-Za-z0-9_-]{40,100})/$", LiveQuizConsumer.as_asgi()),
]
