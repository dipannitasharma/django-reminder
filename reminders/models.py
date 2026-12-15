from django.conf import settings
from django.db import models


class Reminder(models.Model):
    class Recurrence(models.TextChoices):
        NONE = "none", "Once"
        DAILY = "daily", "Every day"
        WEEKLY = "weekly", "Every week (same weekday as start_date)"
        MONTHLY = "monthly", "Every month (same day as start_date)"
        DAYS_OF_WEEK = "days_of_week", "Selected weekdays"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reminders")
    title = models.CharField(max_length=200)                 # e.g. "Solve 5 DSA problems"
    notes = models.TextField(blank=True)
    timezone = models.CharField(max_length=64, default="Asia/Kolkata")  # IANA name
    start_date = models.DateField()
    time_of_day = models.TimeField()                          # local time, e.g. 20:00
    recurrence = models.CharField(max_length=20, choices=Recurrence.choices, default=Recurrence.NONE)
    days_of_week = models.JSONField(default=list, blank=True)  # 0=Mon ... 6=Sun
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    next_run_at = models.DateTimeField(null=True, blank=True, db_index=True)  # UTC
    last_sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["next_run_at"]

    def __str__(self):
        return f"{self.title} ({self.recurrence})"
