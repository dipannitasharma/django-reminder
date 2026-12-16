from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers

from .models import Reminder
from .services import next_occurrence

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    email = serializers.EmailField(required=True)

    class Meta:
        model = User
        fields = ["username", "email", "password"]

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class ReminderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reminder
        fields = [
            "id", "title", "notes", "timezone", "start_date", "time_of_day",
            "recurrence", "days_of_week", "end_date", "is_active",
            "next_run_at", "last_sent_at",
        ]
        read_only_fields = ["next_run_at", "last_sent_at"]

    def validate_timezone(self, value):
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError):
            raise serializers.ValidationError("Use an IANA timezone, e.g. 'Asia/Kolkata'.")
        return value

    def validate(self, attrs):
        get = lambda k, default=None: attrs.get(k, getattr(self.instance, k, default))
        if get("recurrence") == "days_of_week":
            days = get("days_of_week", [])
            if not days or any(not isinstance(x, int) or not 0 <= x <= 6 for x in days):
                raise serializers.ValidationError({"days_of_week": "Give weekdays as ints 0 (Mon) to 6 (Sun)."})
        end, start = get("end_date"), get("start_date")
        if end and start and end < start:
            raise serializers.ValidationError({"end_date": "Must be on or after start_date."})
        return attrs

    def _schedule(self, instance):
        instance.next_run_at = next_occurrence(instance, timezone.now())
        if instance.next_run_at is None:
            raise serializers.ValidationError("This schedule never fires in the future.")
        instance.save()
        return instance

    def create(self, validated_data):
        instance = Reminder(user=self.context["request"].user, **validated_data)
        return self._schedule(instance)

    def update(self, instance, validated_data):
        for k, v in validated_data.items():
            setattr(instance, k, v)
        return self._schedule(instance)
