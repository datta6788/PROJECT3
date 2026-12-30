from enum import StrEnum

from pydantic import AwareDatetime, StrictBool

from .applications import Application
from .common import APIModel, Identifier
from .jobs import Job


class ResponseFilter(StrEnum):
    ALL = "all"
    RECEIVED = "received"
    AWAITING = "awaiting"


class EmployerResponse(APIModel):
    id: Identifier
    application_id: Identifier
    subject: str
    sender: str
    received_at: AwareDatetime
    body: str
    read: StrictBool = False
    original_url: str | None = None


class ResponseRow(APIModel):
    application: Application
    job: Job
    response: EmployerResponse | None = None


class ResponseReadRequest(APIModel):
    read: StrictBool

class ResponseSummary(APIModel):
    new_responses: int
    received: int
    awaiting: int
