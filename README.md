# Django Reminder API

JWT-authenticated reminder backend with fully custom schedules.

## Run
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py runserver
    # in two other terminals (needs Redis running):
    celery -A config worker -l info
    celery -A config beat -l info

## Endpoints
| Method | URL | Notes |
|---|---|---|
| POST | /api/auth/register/ | username, email, password |
| POST | /api/auth/login/ | returns access + refresh |
| POST | /api/auth/refresh/ | |
| GET/POST | /api/reminders/ | list / create |
| GET/PUT/PATCH/DELETE | /api/reminders/<id>/ | |

Send header `Authorization: Bearer <access>`.

## Example: "5 DSA problems, every day at 8 PM"
    {
      "title": "Solve 5 DSA problems",
      "notes": "Arrays + DP today",
      "start_date": "2026-12-15",
      "time_of_day": "20:00",
      "timezone": "Asia/Kolkata",
      "recurrence": "daily"
    }

recurrence: none | daily | weekly | monthly | days_of_week (+ "days_of_week": [0,2,4], 0=Mon).
Optional: end_date, is_active (set false to pause).

## Real emails
Dev mode prints emails to the console. For real delivery, change `MAILERS` in settings.py
to the SMTP backend (Django 6.1: see the email docs) or, on older Django, set EMAIL_BACKEND/EMAIL_HOST etc.
