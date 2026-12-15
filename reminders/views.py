from rest_framework import generics, permissions, viewsets

from .models import Reminder
from .serializers import RegisterSerializer, ReminderSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class ReminderViewSet(viewsets.ModelViewSet):
    serializer_class = ReminderSerializer

    def get_queryset(self):  # users only ever see their own reminders
        return Reminder.objects.filter(user=self.request.user)
