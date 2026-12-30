from fastapi import APIRouter, status

from app.api.dependencies import Limit, Offset, Search, Services
from app.schemas.applications import ApplicationCreate, ApplicationDetail, ApplicationStatus, AnswerRequest, ApprovalRequest
from app.schemas.pages import ApplicationPage

router = APIRouter(prefix="/applications", tags=["Applications"])


@router.get("", response_model=ApplicationPage)
def applications(services: Services, search: Search = "", status: ApplicationStatus | None = None,
                 limit: Limit = 100, offset: Offset = 0):
    return services.queries.applications(search, status, limit, offset)


@router.get("/{application_id}", response_model=ApplicationDetail)
def application(application_id: str, services: Services):
    return services.applications.detail(application_id)


@router.post("", response_model=ApplicationDetail, status_code=status.HTTP_201_CREATED)
def prepare(body: ApplicationCreate, services: Services):
    return services.applications.prepare(body.job_id)


@router.patch("/{application_id}/answer", response_model=ApplicationDetail)
def answer(application_id: str, body: AnswerRequest, services: Services):
    return services.applications.answer(application_id, body.answer)


@router.post("/{application_id}/approve", response_model=ApplicationDetail)
def approve(application_id: str, body: ApprovalRequest, services: Services):
    return services.applications.approve(application_id, body.confirmed, body.review_token)
