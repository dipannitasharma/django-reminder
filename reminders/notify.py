from django.core.mail import send_mail


def notify(user, title, body):
    if not user.email:
        return                      # nobody to email, skip quietly
    send_mail(f"Reminder: {title}", body, None, [user.email], fail_silently=False)