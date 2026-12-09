import logging
from smtplib import SMTPException

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def send_user_notification(user, subject, message, event):
    recipient = user.email
    if not recipient:
        logger.warning("Notification email skipped because the account has no email address (event=%s).", event)
        return False
    try:
        sent = send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [recipient],
            fail_silently=False,
        )
    except (OSError, SMTPException, ImproperlyConfigured, ValueError):
        logger.exception("Notification email delivery failed (event=%s).", event)
        return False
    if sent != 1:
        logger.error("Notification email backend did not send the message (event=%s).", event)
        return False
    return True
