from datetime import date, datetime, time, timezone as tz
from django.contrib.auth import get_user_model
from django.core import mail
from rest_framework.test import APITestCase
from django.core.management import call_command

from .models import Reminder



class ReminderTests(APITestCase):
    def setUp(self):
        self.client.post("/api/auth/register/", {"username": "a", "email": "a@x.com", "password": "pass12345"})
        tok = self.client.post("/api/auth/login/", {"username": "a", "password": "pass12345"}).data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tok}")

    def test_daily_8pm(self):
        r = self.client.post("/api/reminders/", {
            "title": "Solve 5 DSA", "start_date": "2030-01-01", "time_of_day": "20:00",
            "timezone": "Asia/Kolkata", "recurrence": "daily"}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertTrue(r.data["next_run_at"].startswith("2030-01-01T14:30"))  # 20:00 IST = 14:30 UTC

    def test_fire_and_reschedule(self):
        self.client.post("/api/reminders/", {
            "title": "DSA", "start_date": "2030-01-01", "time_of_day": "20:00",
            "recurrence": "daily"}, format="json")
        Reminder.objects.update(next_run_at=datetime(2020, 1, 1, tzinfo=tz.utc))
        call_command("send_due_reminders")
        self.assertEqual(len(mail.outbox), 1)
        self.assertGreater(Reminder.objects.get().next_run_at.year, 2020)

    def test_weekdays_and_isolation(self):
        r = self.client.post("/api/reminders/", {
            "title": "Gym", "start_date": "2030-01-01", "time_of_day": "07:00",
            "recurrence": "days_of_week", "days_of_week": [0, 2, 4]}, format="json")
        self.assertEqual(r.status_code, 201)
        self.client.credentials()
        self.assertEqual(self.client.get("/api/reminders/").status_code, 401)
