from enum import StrEnum
from typing import Annotated, Literal

from pydantic import AwareDatetime, StrictBool, StringConstraints

from .common import APIModel, Identifier
from .jobs import Job
from .profile import Profile


class ApplicationStatus(StrEnum):
    PENDING = "pending"
    READY = "ready"
    APPROVED = "approved"
    APPLIED = "applied"  # Only historical fictional fixtures in Phase 7.


class Application(APIModel):
    id: Identifier
    job_id: Identifier
    created_at: AwareDatetime
    status: ApplicationStatus
    missing_question: str | None = None
    answer: str | None = None
    approved_at: AwareDatetime | None = None
    applied_at: AwareDatetime | None = None


class ApplicationCreate(APIModel):
    job_id: Identifier


AnswerText = Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=5000)]
ReviewToken = Annotated[str, StringConstraints(strict=True, pattern=r"^[a-f0-9]{64}$")]


class AnswerRequest(APIModel):
    answer: AnswerText


class ApprovalRequest(APIModel):
    confirmed: StrictBool
    review_token: ReviewToken


class ReviewSnapshot(APIModel):
    application_id: Identifier
    job: Job
    profile: Profile
    missing_question: str | None = None
    answer: str | None = None


class ApprovalRecord(APIModel):
    review_token: ReviewToken
    approved_at: AwareDatetime
    mode: Literal["demo"] = "demo"
    snapshot: ReviewSnapshot


class ApplicationDetail(APIModel):
    application: Application
    job: Job
    profile: Profile
    review_token: str | None = None
    approval: ApprovalRecord | None = None

class ApplicationSummary(APIModel):
    applied: int
    pending: int
    ready: int
    approved: int
