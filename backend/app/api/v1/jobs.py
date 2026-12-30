from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Query

from app.api.dependencies import Limit, Offset, Search, Services
from app.schemas.common import Page
from app.schemas.jobs import Job

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.get("", response_model=Page[Job])
def jobs(
    services: Services, search: Search = "", day: date | None = None,
    job_type: Annotated[Literal["Full-time", "Part-time", "Internship", "Contract"] | None, Query(alias="jobType")] = None,
    work_mode: Annotated[Literal["Remote", "Hybrid", "On-site"] | None, Query(alias="workMode")] = None,
    limit: Limit = 100, offset: Offset = 0,
):
    return services.queries.jobs(search, day, job_type, work_mode, limit, offset)


@router.get("/{job_id}", response_model=Job)
def job(job_id: str, services: Services):
    return services.queries.job(job_id)
