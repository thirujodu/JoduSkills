import base64
import http.client
import json
import logging
from email.message import Message
from email.utils import parseaddr
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)

RESEND_API_URL = "https://api.resend.com/emails"
RESEND_DOMAINS_API_URL = "https://api.resend.com/domains"


class ResendEmailBackendError(OSError):
    pass


def is_test_sender(sender):
    address = parseaddr(sender)[1]
    domain = address.rpartition("@")[2].lower().rstrip(".")
    return (
        not domain
        or domain == "resend.dev"
        or domain == "localhost"
        or domain.endswith((".test", ".example", ".invalid"))
        or domain in {"example.com", "example.net", "example.org"}
    )


def resend_sender_is_verified(api_key, sender, timeout=10):
    if not api_key or is_test_sender(sender):
        return False
    address = parseaddr(sender)[1]
    domain = address.rpartition("@")[2].lower().rstrip(".")
    if not domain:
        return False

    request = Request(
        RESEND_DOMAINS_API_URL,
        headers={"Authorization": f"Bearer {api_key}"},
        method="GET",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        logger.error("Resend sender verification request failed with HTTP %s.", error.code)
        return False
    except (
        URLError,
        TimeoutError,
        OSError,
        http.client.HTTPException,
        UnicodeDecodeError,
        json.JSONDecodeError,
    ):
        logger.error("Resend sender verification request failed.")
        return False

    domains = data.get("data") if isinstance(data, dict) else None
    return bool(
        isinstance(domains, list)
        and any(
            isinstance(item, dict)
            and str(item.get("name", "")).lower().rstrip(".") == domain
            and item.get("status") == "verified"
            for item in domains
        )
    )


class ResendEmailBackend(BaseEmailBackend):
    def __init__(self, api_key=None, timeout=None, fail_silently=False, **kwargs):
        super().__init__(fail_silently=fail_silently)
        self.api_key = api_key if api_key is not None else getattr(settings, "RESEND_API_KEY", "")
        self.timeout = timeout if timeout is not None else settings.EMAIL_TIMEOUT

    def send_messages(self, email_messages):
        sent_count = 0
        for email_message in email_messages:
            if self._send(email_message):
                sent_count += 1
        return sent_count

    def _send(self, email_message):
        if not self.api_key:
            return self._fail("RESEND_API_KEY is not configured.")
        try:
            payload = self._payload(email_message)
            request = Request(
                RESEND_API_URL,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            with urlopen(request, timeout=self.timeout) as response:
                response.read()
        except HTTPError as error:
            logger.error("Resend email request failed with HTTP %s.", error.code)
            return self._fail(f"Resend API returned HTTP {error.code}.")
        except (URLError, TimeoutError, OSError, http.client.HTTPException):
            logger.error("Resend email request failed.")
            return self._fail("Resend API request failed.")
        return True

    def _fail(self, message):
        if self.fail_silently:
            return False
        raise ResendEmailBackendError(message)

    @staticmethod
    def _payload(email_message):
        payload = {
            "from": email_message.from_email or settings.DEFAULT_FROM_EMAIL,
            "to": list(email_message.to or []),
            "subject": email_message.subject or "",
        }
        if email_message.cc:
            payload["cc"] = list(email_message.cc)
        if email_message.bcc:
            payload["bcc"] = list(email_message.bcc)
        if email_message.reply_to:
            payload["reply_to"] = list(email_message.reply_to)

        if email_message.content_subtype == "html":
            payload["html"] = email_message.body
        else:
            payload["text"] = email_message.body
        for content, mimetype in getattr(email_message, "alternatives", []):
            if mimetype == "text/html":
                payload["html"] = content
            elif mimetype == "text/plain":
                payload["text"] = content

        attachments = [
            ResendEmailBackend._attachment_payload(attachment, email_message.encoding)
            for attachment in email_message.attachments
        ]
        if attachments:
            payload["attachments"] = attachments
        return payload

    @staticmethod
    def _attachment_payload(attachment, encoding):
        if isinstance(attachment, Message):
            filename = attachment.get_filename() or "attachment"
            content_type = attachment.get_content_type()
            content = attachment.get_payload(decode=True)
            if content is None:
                content = attachment.get_payload()
        else:
            filename, content, *metadata = attachment
            content_type = metadata[0] if metadata else None

        if isinstance(content, str):
            content = content.encode(encoding or settings.DEFAULT_CHARSET)
        result = {
            "filename": filename,
            "content": base64.b64encode(content).decode("ascii"),
        }
        if content_type:
            result["content_type"] = content_type
        return result
