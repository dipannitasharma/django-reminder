import os

import requests
from django.core.mail import send_mail


def notify(user, title, body):
    if not user.email:
        return
    api_key = os.getenv("BREVO_API_KEY")
    if not api_key:                      # local development: print to console
        send_mail(f"Reminder: {title}", body, None, [user.email])
        return
    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={"api-key": api_key, "accept": "application/json",
                 "content-type": "application/json"},
        json={
            "sender": {"name": "Reminder App", "email": os.environ["BREVO_SENDER_EMAIL"]},
            "to": [{"email": user.email}],
            "subject": f"Reminder: {title}",
            "textContent": body,
        },
        timeout=10,
    )
    resp.raise_for_status()              # an error makes the command retry next minute