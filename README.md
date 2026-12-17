# Django Reminder API

A backend for fully customisable reminders. Users sign up, log in with a JWT, and create reminders with their own date, time, timezone, and repeat rule (for example "Solve 5 DSA problems, every day at 8 PM"). A scheduled trigger emails each user when a reminder is due, then moves it to its next occurrence.

## Features

- User registration and login with JWT authentication
- Per-user reminders (users only ever see their own)
- Custom date, time of day, and timezone per reminder
- Repeat rules: once, daily, weekly, monthly, or selected weekdays
- Optional end date, and a pause switch (`is_active`)
- Email delivery through Brevo's API (free tier), with a console fallback for local development
- Runs on free tiers: Render, Supabase, Brevo, cron-job.org

## How it works

```
Client ──> Django API ──> Database (reminders with next_run_at)
                               ^
cron-job.org (every minute) ──> POST /api/internal/send-due/
                               └─> send_due_reminders command
                                     ├─ finds reminders where next_run_at <= now
                                     ├─ emails the user (Brevo)
                                     └─ computes and saves the next next_run_at
```

1. Creating a reminder stores the rule (start date, time, timezone, recurrence) and computes `next_run_at` in UTC.
2. Every minute an external timer calls a protected URL. That runs the `send_due_reminders` command.
3. For each due reminder the command sends an email, records `last_sent_at`, and calculates the next run. One-off reminders and reminders past their `end_date` switch themselves off.
4. If an email fails, the reminder stays due and is retried each minute for up to one hour, then that occurrence is skipped.

## Project structure

```
reminder_app/
├── manage.py
├── requirements.txt
├── config/
│   ├── settings.py
│   └── urls.py
└── reminders/
    ├── models.py          # Reminder table
    ├── serializers.py     # validation, saving, next_run_at calculation
    ├── views.py           # register, reminders CRUD, protected send-due trigger
    ├── urls.py
    ├── services.py        # next_occurrence(): the scheduling logic
    ├── notify.py          # email delivery (Brevo API, console fallback)
    ├── admin.py
    ├── tests.py
    └── management/commands/send_due_reminders.py
```

## Run locally

Requirements: Python 3.10 or newer.

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser  # optional, for /admin/
python manage.py runserver
```

The API is at `http://127.0.0.1:8000`. Locally the app uses SQLite, `DEBUG` is on, and emails print to the terminal.

### Run the tests

```bash
python manage.py test
```

### Try sending a reminder locally

1. Create a reminder through the API (see below).
2. Make it overdue in the Django shell:
   ```bash
   python manage.py shell
   ```
   ```python
   from datetime import timedelta
   from django.utils import timezone
   from reminders.models import Reminder
   Reminder.objects.update(next_run_at=timezone.now() - timedelta(minutes=1))
   ```
3. Run the sender:
   ```bash
   python manage.py send_due_reminders
   ```
   The email text prints in the terminal and `next_run_at` moves forward. The user must have an email address.

## API

Send the header `Authorization: Bearer <access_token>` on every reminders request.

| Method | URL | Purpose |
|---|---|---|
| POST | `/api/auth/register/` | Create an account (`username`, `email`, `password`, at least 8 characters) |
| POST | `/api/auth/login/` | Returns `access` and `refresh` tokens |
| POST | `/api/auth/refresh/` | New access token from a refresh token |
| GET, POST | `/api/reminders/` | List and create reminders |
| GET, PUT, PATCH, DELETE | `/api/reminders/<id>/` | Read, edit, pause, or delete one reminder |
| POST | `/api/internal/send-due/` | Run the sender (needs the `X-Cron-Key` header) |

### Reminder fields

| Field | Description |
|---|---|
| `title` | Short text, for example "Solve 5 DSA problems" |
| `notes` | Optional longer text used as the email body |
| `start_date` | First day, `YYYY-MM-DD` |
| `time_of_day` | Local time, `HH:MM` (24-hour) |
| `timezone` | IANA name such as `Asia/Kolkata` (default) |
| `recurrence` | `none`, `daily`, `weekly`, `monthly`, or `days_of_week` |
| `days_of_week` | List of integers for `days_of_week`, where 0 is Monday and 6 is Sunday |
| `end_date` | Optional last day |
| `is_active` | Set to `false` to pause |
| `next_run_at`, `last_sent_at` | Read-only, set by the server (UTC) |

### Examples

Every day at 8 PM:
```json
{
  "title": "Solve 5 DSA problems",
  "notes": "Arrays and DP today",
  "start_date": "2026-12-16",
  "time_of_day": "20:00",
  "timezone": "Asia/Kolkata",
  "recurrence": "daily"
}
```

Monday, Wednesday, Friday at 7 AM:
```json
{ "title": "Gym", "start_date": "2026-12-16", "time_of_day": "07:00",
  "recurrence": "days_of_week", "days_of_week": [0, 2, 4] }
```

Once only:
```json
{ "title": "Submit form", "start_date": "2026-12-20", "time_of_day": "18:30", "recurrence": "none" }
```

30-day challenge with an end date:
```json
{ "title": "Daily practice", "start_date": "2026-12-16", "time_of_day": "20:00",
  "recurrence": "daily", "end_date": "2027-01-14" }
```

Times in responses are UTC, so 20:00 IST appears as `14:30:00Z`.

## Environment variables

| Variable | Where | Purpose |
|---|---|---|
| `DJANGO_SECRET_KEY` | Production (required) | Django secret key |
| `DJANGO_DEBUG` | Production | Set to `0` in production (default is `1` locally) |
| `DJANGO_ALLOWED_HOSTS` | Optional | Comma-separated hosts. Render's own hostname is added automatically |
| `DATABASE_URL` | Production | PostgreSQL connection string. If unset, SQLite is used |
| `BREVO_API_KEY` | Production | Brevo API key. If unset, emails print to the console |
| `BREVO_SENDER_EMAIL` | Production | Sender address verified in Brevo |
| `CRON_SECRET` | Production | Secret expected in the `X-Cron-Key` header |
| `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_PASSWORD` | Web service only | Create the admin account during the build |

Generate a secret key with:
```bash
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

## Deploy for free

### 1. Database (Supabase)
1. Create a project at supabase.com with a database password using only letters and numbers.
2. Click Connect and copy the Session pooler connection string (port 5432). Insert your password.
3. This string is your `DATABASE_URL`.

### 2. Email (Brevo)
1. Create a free account at brevo.com.
2. Add and verify a sender address under Senders.
3. Create an API key under SMTP & API. This is your `BREVO_API_KEY`.

### 3. Web service (Render)
1. Push the project to GitHub, with `manage.py` at the top level of the repository.
2. In Render, create an Environment Group holding `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, `DATABASE_URL`, `BREVO_API_KEY`, `BREVO_SENDER_EMAIL`, and `CRON_SECRET`.
3. Create a Web Service from the repository on the Free instance type, in any region.
   - Build command:
     ```
     pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate && (python manage.py createsuperuser --noinput || true)
     ```
   - Start command: `gunicorn config.wsgi:application`
4. Link the Environment Group and add the three `DJANGO_SUPERUSER_*` variables to this service.
5. When the deploy finishes, open `/admin/` on your URL and log in.

Do not create a Render Cron Job. It is a paid service, and the next step replaces it.

### 4. Timer (cron-job.org)
1. Create a free account and click Create cronjob.
2. URL: `https://YOUR-APP.onrender.com/api/internal/send-due/`
3. Schedule: every 1 minute.
4. Request method: `POST`. Add the header `X-Cron-Key` with your `CRON_SECRET` as the value.
5. Use Test run. A healthy response is `200` with `{"result":"Sent 0 of 0 due reminders"}`.

The every-minute calls also keep the free Render service from going to sleep.

### 5. Test end to end
Register with a real email, log in, and create a reminder due a few minutes from now. Within a minute or two of its time, the cron-job.org history should show `Sent 1 of 1 due reminders` and the email should arrive (check spam).

## Limits of the free setup

- Reminders can arrive up to about two minutes late, because of the one-minute timer and its start delay.
- Render's free web service has limited monthly instance hours and can restart at any time. A restart delays reminders by at most a tick; overdue reminders stay due and go out next minute.
- Brevo's free plan allows 300 emails per day.
- Supabase's free database has a 500 MB limit and can pause if inactive. Resume it from the Supabase dashboard if it does.
- Emails sent from a free-mail address may land in spam.
- Free tiers change over time. Check each provider's current limits.

## Troubleshooting

| Problem | Likely cause |
|---|---|
| `401 Unauthorized` | Missing or expired token. Log in or refresh again |
| "This schedule never fires in the future" | A `none` reminder in the past, or `end_date` already passed |
| `DisallowedHost` | Host not allowed. Check `ALLOWED_HOSTS` and that the latest settings were pushed |
| Admin pages unstyled | `collectstatic` or the WhiteNoise middleware is missing |
| cron-job.org test returns 404 | `X-Cron-Key` header does not match `CRON_SECRET` |
| Test run times out | The free service was asleep. Run it again after a minute |
| `Sent 0 of 0` | Nothing is due yet. Check `next_run_at` in `/admin/` |
| Email not arriving | User has no email, sender not verified in Brevo, or it went to spam. Check the Render logs |
| Database connection error | Wrong `DATABASE_URL`, password characters not URL-safe, or the Supabase project is paused |

## Security notes

- Keep secrets in environment variables. Never commit them. `.env`, `db.sqlite3`, and `venv/` belong in `.gitignore`.
- The send-due URL is protected by `CRON_SECRET` and returns 404 without the right key.
- Login and signup are rate limited for anonymous callers.
- Access tokens last 30 minutes. Refresh tokens last 14 days.
- Run `python manage.py check --deploy` before going live and fix any warnings.

## Possible next steps

- A front end (web or mobile) that calls these endpoints
- Push notifications (for example Firebase) in addition to email
- Snooze and "mark done" endpoints
- A password reset flow
