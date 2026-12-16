from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from reminders.models import Reminder
from reminders.notify import notify
from reminders.services import next_occurrence

GIVE_UP_AFTER = timedelta(hours=1)


class Command(BaseCommand):
    help = "Send every reminder that is due, then schedule its next run"

    def handle(self, *args, **options):
        now = timezone.now()
        ids = list(Reminder.objects.filter(is_active=True, next_run_at__lte=now)
                   .values_list("id", flat=True))
        sent = 0
        for rid in ids:
            with transaction.atomic():
                r = (Reminder.objects.select_for_update(skip_locked=True)
                     .select_related("user")
                     .filter(id=rid, is_active=True, next_run_at__lte=now).first())
                if r is None:
                    continue                      # another run already took it
                try:
                    notify(r.user, r.title, r.notes or r.title)
                    r.last_sent_at = now
                    sent += 1
                except Exception as exc:
                    self.stderr.write(f"Reminder {r.id} failed: {exc}")
                    if now - r.next_run_at < GIVE_UP_AFTER:
                        continue                  # keep it due, retry next minute
                r.next_run_at = next_occurrence(r, now)
                if r.next_run_at is None:
                    r.is_active = False
                r.save()
        self.stdout.write(f"Sent {sent} of {len(ids)} due reminders")