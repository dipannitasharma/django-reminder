import calendar
from datetime import datetime, timedelta, timezone as dt_tz
from zoneinfo import ZoneInfo


def _matches(r, d):
    rec = r.recurrence
    if rec == "none":
        return d == r.start_date
    if rec == "daily":
        return True
    if rec == "weekly":
        return d.weekday() == r.start_date.weekday()
    if rec == "monthly":
        last = calendar.monthrange(d.year, d.month)[1]
        return d.day == min(r.start_date.day, last)
    if rec == "days_of_week":
        return d.weekday() in r.days_of_week
    return False


def next_occurrence(r, after):
    """Next UTC datetime strictly after `after` when reminder `r` should fire, or None."""
    tz = ZoneInfo(r.timezone)
    d = max(r.start_date, after.astimezone(tz).date())
    for _ in range(400):
        if r.end_date and d > r.end_date:
            return None
        if _matches(r, d):
            candidate = datetime.combine(d, r.time_of_day, tzinfo=tz)
            if candidate > after:
                return candidate.astimezone(dt_tz.utc)
        d += timedelta(days=1)
    return None
