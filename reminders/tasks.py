from celery import shared_task
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from .models import Reminder
from .services import next_occurrence


@shared_task
def send_due_reminders():
    now = timezone.now()
    with transaction.atomic():
        due = (Reminder.objects.select_for_update(skip_locked=True)
               .select_related("user")
               .filter(is_active=True, next_run_at__lte=now))
        for r in due:
            if r.user.email:
                send_mail(
                    subject=f"Reminder: {r.title}",
                    message=r.notes or r.title,
                    from_email=None,
                    recipient_list=[r.user.email],
                )
            r.last_sent_at = now
            r.next_run_at = next_occurrence(r, now)
            if r.next_run_at is None:      # one-off or past end_date
                r.is_active = False
            r.save()
