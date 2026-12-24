import html
import logging
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

from app.core.config import settings

logger = logging.getLogger("pointzero.email")

MAX_ATTEMPTS = 4

# One worker, so a broadcast goes out one email at a time instead of tripping Resend's rate limit.
_queue = ThreadPoolExecutor(max_workers=1, thread_name_prefix="email")


def _send(to: str, subject: str, body: str, reply_to: str | None = None) -> bool:
    """Returns whether Resend accepted the email. Logs failures (never the recipient's address) and never raises."""
    payload = {"from": settings.EMAIL_FROM, "to": [to], "subject": subject, "html": body}
    if reply_to:
        payload["reply_to"] = reply_to
    try:
        for attempt in range(1, MAX_ATTEMPTS + 1):
            res = httpx.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}"},
                json=payload,
                timeout=10,
            )
            if res.status_code == 429 and attempt < MAX_ATTEMPTS:
                time.sleep(attempt)
                continue
            if res.is_error:
                logger.error("Email not sent: Resend returned %s: %s", res.status_code, res.text[:300])
            return res.is_success
    except Exception as exc:
        logger.error("Email not sent: %s", type(exc).__name__)
    return False


def send_email(to: str, subject: str, message: str):
    if not settings.RESEND_API_KEY:
        logger.warning("Email skipped: RESEND_API_KEY is not set")
        return
    body = (
        f"<div style='font-family:sans-serif'><h2>{html.escape(subject)}</h2>"
        f"<p>{html.escape(message)}</p><p>- POINTZERO</p></div>"
    )
    _queue.submit(_send, to, subject, body)


def send_contact_message(name: str, email: str, subject: str, message: str) -> bool:
    """Deliver a contact form message to the team. Waits for the result, so the visitor is told the truth."""
    if not settings.RESEND_API_KEY:
        logger.warning("Contact message not sent: RESEND_API_KEY is not set")
        return False
    body = (
        f"<div style='font-family:sans-serif'><p><strong>From:</strong> {html.escape(name)} "
        f"&lt;{html.escape(email)}&gt;</p><p><strong>Subject:</strong> {html.escape(subject)}</p>"
        f"<p style='white-space:pre-wrap'>{html.escape(message)}</p>"
        "<p style='color:#666'>Sent from the Point Zero contact form. Reply to answer them directly.</p></div>"
    )
    return _send(settings.CONTACT_EMAIL, f"[Contact] {' '.join(subject.split())}", body, reply_to=email)
