from fastapi import APIRouter

from app.api.dependencies import Limit, Offset, Search, Services
from app.schemas.pages import ResponsePage
from app.schemas.responses import EmployerResponse, ResponseFilter, ResponseReadRequest

router = APIRouter(prefix="/responses", tags=["Responses"])


@router.get("", response_model=ResponsePage)
def responses(services: Services, search: Search = "", status: ResponseFilter = ResponseFilter.ALL,
              limit: Limit = 100, offset: Offset = 0):
    return services.queries.responses(search, status, limit, offset)


@router.get("/{response_id}", response_model=EmployerResponse)
def response(response_id: str, services: Services):
    return services.queries.response(response_id)


@router.patch("/{response_id}/read", response_model=EmployerResponse)
def mark_read(response_id: str, body: ResponseReadRequest, services: Services):
    return services.queries.mark_response(response_id, body.read)
