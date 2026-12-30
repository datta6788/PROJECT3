from datetime import date

from fastapi import APIRouter

from app.api.dependencies import Services
from app.schemas.system import DashboardStats

router = APIRouter(tags=["Dashboard"])


@router.get("/dashboard", response_model=DashboardStats)
def dashboard(services: Services, day: date | None = None):
    return services.queries.dashboard(day)
