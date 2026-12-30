"""Optional draft profile values: validate supplied data, not invented facts."""
import re
from typing import Annotated
from urllib.parse import urlsplit

from pydantic import AfterValidator, StringConstraints

from .common import APIModel, PatchModel, ShortText


def email_address(value: str) -> str:
    if value and not re.fullmatch(r"[^\s@]+@[^\s@]+", value):
        raise ValueError("Enter a valid email address.")
    return value


def graduation_year(value: str) -> str:
    if value and not re.fullmatch(r"[0-9]{4}", value):
        raise ValueError("Enter a four-digit graduation year.")
    return value


def web_url(value: str) -> str:
    if not value:
        return value
    try:
        parsed = urlsplit(value)
        # Accessing port also rejects invalid numeric ports.
        _ = parsed.port
        if (parsed.scheme not in {"http", "https"} or not parsed.hostname
                or parsed.username is not None or parsed.password is not None
                or any(character.isspace() for character in value)):
            raise ValueError("invalid URL")
    except ValueError as exc:
        raise ValueError("Enter a valid HTTP or HTTPS link.") from exc
    return value


def resume_filename(value: str) -> str:
    if value and (not re.search(r"\.(pdf|docx?)$", value, re.IGNORECASE)
                  or "/" in value or "\\" in value or "\x00" in value):
        raise ValueError("Provide a PDF or Word filename only.")
    return value


EmailText = Annotated[ShortText, AfterValidator(email_address)]
YearText = Annotated[ShortText, AfterValidator(graduation_year)]
WebLink = Annotated[
    str, StringConstraints(strict=True, strip_whitespace=True, max_length=2048),
    AfterValidator(web_url)
]
ResumeName = Annotated[ShortText, AfterValidator(resume_filename)]


class Profile(APIModel):
    name: ShortText = ""
    email: EmailText = ""
    phone: ShortText = ""
    location: ShortText = ""
    degree: ShortText = ""
    graduation_year: YearText = ""
    experience: ShortText = ""
    linkedin: WebLink = ""
    github: WebLink = ""
    portfolio: WebLink = ""
    resume_name: ResumeName = ""


class ProfilePatch(PatchModel):
    name: ShortText | None = None
    email: EmailText | None = None
    phone: ShortText | None = None
    location: ShortText | None = None
    degree: ShortText | None = None
    graduation_year: YearText | None = None
    experience: ShortText | None = None
    linkedin: WebLink | None = None
    github: WebLink | None = None
    portfolio: WebLink | None = None
    resume_name: ResumeName | None = None
