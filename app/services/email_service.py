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


def _send(to: str, subject: str, body: str):
    """Runs in the background. Logs failures (never the recipient's address) and never raises."""
    try:
        for attempt in range(1, MAX_ATTEMPTS + 1):
            res = httpx.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}"},
                json={"from": settings.EMAIL_FROM, "to": [to], "subject": subject, "html": body},
                timeout=10,
            )
            if res.status_code == 429 and attempt < MAX_ATTEMPTS:
                time.sleep(attempt)
                continue
            if res.is_error:
                logger.error("Email not sent: Resend returned %s: %s", res.status_code, res.text[:300])
            return
    except Exception as exc:
        logger.error("Email not sent: %s", type(exc).__name__)


def send_email(to: str, subject: str, message: str):
    if not settings.RESEND_API_KEY:
        logger.warning("Email skipped: RESEND_API_KEY is not set")
        return
    body = (
        f"<div style='font-family:sans-serif'><h2>{html.escape(subject)}</h2>"
        f"<p>{html.escape(message)}</p><p>- POINTZERO</p></div>"
    )
    _queue.submit(_send, to, subject, body)
