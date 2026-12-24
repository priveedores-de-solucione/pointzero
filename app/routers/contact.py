from fastapi import APIRouter, Depends

from app.core.exceptions import AppError
from app.middleware.rate_limit import rate_limit
from app.schemas.contact import ContactMessage
from app.services.email_service import send_contact_message
from app.utils.helpers import ok

router = APIRouter(prefix="/contact", tags=["Contact"])


@router.post("", status_code=201, dependencies=[Depends(rate_limit(5, 3600))])
def send_message(body: ContactMessage):
    if not send_contact_message(body.name, body.email, body.subject, body.message):
        raise AppError(503, "EMAIL_UNAVAILABLE", "Your message could not be sent")
    return ok({"message": "Message sent"})
