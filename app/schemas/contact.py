from typing import Annotated

from pydantic import BaseModel, EmailStr, StringConstraints


def _text(max_length: int):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=max_length)]


class ContactMessage(BaseModel):
    name: _text(100)
    email: EmailStr
    subject: _text(150)
    message: _text(5000)
