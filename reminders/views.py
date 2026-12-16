from rest_framework import generics, permissions, viewsets

from .models import Reminder
from .serializers import RegisterSerializer, ReminderSerializer
import hmac
import io

from django.conf import settings
from django.core.management import call_command
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class ReminderViewSet(viewsets.ModelViewSet):
    serializer_class = ReminderSerializer

    def get_queryset(self):  # users only ever see their own reminders
        return Reminder.objects.filter(user=self.request.user)


class SendDueView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = []          # the every-minute pings must not be rate limited

    def post(self, request):
        key = settings.CRON_SECRET
        sent = request.headers.get("X-Cron-Key", "")
        if not key or not hmac.compare_digest(sent.encode(), key.encode()):
            return Response(status=404)      # pretend the URL doesn't exist
        out = io.StringIO()
        call_command("send_due_reminders", stdout=out)
        return Response({"result": out.getvalue().strip()})