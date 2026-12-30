"""Read-side logic shared by the API routes."""
from collections import defaultdict
from datetime import date
from typing import TypeVar
from zoneinfo import ZoneInfo

from app.core.clock import Clock
from app.core.errors import not_found
from app.repositories.base import Repository
from app.schemas.applications import ApplicationStatus, ApplicationSummary
from app.schemas.common import Page
from app.schemas.jobs import Job
from app.schemas.pages import ApplicationPage, ResponsePage
from app.schemas.responses import EmployerResponse, ResponseFilter, ResponseRow, ResponseSummary
from app.schemas.system import DashboardStats

T = TypeVar("T")


def matches(search: str, *values: str) -> bool:
    def normalize(value: str) -> str:
        return " ".join(value.split()).casefold()
    return normalize(search) in normalize(" ".join(values))


def paginate(items: list[T], limit: int, offset: int) -> dict:
    return {"items": items[offset:offset + limit], "total": len(items), "limit": limit, "offset": offset}


class QueryService:
    def __init__(self, repo: Repository, clock: Clock, zone: ZoneInfo):
        self.repo = repo
        self.clock = clock
        self.zone = zone

    def dashboard(self, day: date | None = None) -> DashboardStats:
        selected = day or self.clock().astimezone(self.zone).date()
        with self.repo.transaction():
            jobs = self.repo.list_jobs()
            applications = self.repo.list_applications()
            responses = self.repo.list_responses()
        def on_day(value) -> bool:
            return value is not None and value.astimezone(self.zone).date() == selected
        today_responses = [response for response in responses if on_day(response.received_at)]
        return DashboardStats(
            day=selected, timezone=self.zone.key,
            jobs=sum(on_day(job.collected_at) for job in jobs),
            applied=sum(app.status == ApplicationStatus.APPLIED and on_day(app.applied_at) for app in applications),
            # Approved has not been submitted and therefore still counts as pending.
            pending=sum(app.status != ApplicationStatus.APPLIED and on_day(app.created_at) for app in applications),
            new_responses=sum(not response.read for response in today_responses),
            todays_responses=len(today_responses),
        )

    def jobs(
        self, search: str, day: date | None, job_type: str | None,
        work_mode: str | None, limit: int, offset: int,
    ) -> Page[Job]:
        rows = [
            job for job in self.repo.list_jobs()
            if (day is None or job.collected_at.astimezone(self.zone).date() == day)
            and (job_type is None or job.type == job_type)
            and (work_mode is None or job.work_mode == work_mode)
            and matches(search, job.title, job.company, job.location, *job.skills)
        ]
        rows.sort(key=lambda job: (job.collected_at, job.id), reverse=True)
        return Page[Job](**paginate(rows, limit, offset))

    def job(self, job_id: str) -> Job:
        job = self.repo.get_job(job_id)
        if job is None:
            raise not_found("Job")
        return job

    def applications(self, search: str, status: ApplicationStatus | None, limit: int, offset: int) -> ApplicationPage:
        with self.repo.transaction():
            applications = self.repo.list_applications()
            jobs = {job.id: job for job in self.repo.list_jobs()}
        rows = [
            app for app in applications
            if (status is None or app.status == status)
            and app.job_id in jobs
            and matches(search, jobs[app.job_id].title, jobs[app.job_id].company)
        ]
        rows.sort(key=lambda app: (app.created_at, app.id), reverse=True)
        summary = ApplicationSummary(**{
            state.value: sum(app.status == state for app in applications)
            for state in ApplicationStatus
        })
        return ApplicationPage(**paginate(rows, limit, offset), summary=summary)

    def responses(self, search: str, status: ResponseFilter, limit: int, offset: int) -> ResponsePage:
        with self.repo.transaction():
            applications = [app for app in self.repo.list_applications() if app.status == ApplicationStatus.APPLIED]
            jobs = {job.id: job for job in self.repo.list_jobs()}
            messages = self.repo.list_responses()
        by_application: dict[str, list[EmployerResponse]] = defaultdict(list)
        for message in messages:
            by_application[message.application_id].append(message)
        rows = []
        for app in applications:
            job = jobs.get(app.job_id)
            if job is None:
                continue
            received = by_application.get(app.id, [])
            if received:
                rows.extend(ResponseRow(application=app, job=job, response=mail) for mail in received)
            else:
                rows.append(ResponseRow(application=app, job=job))
        received_count = sum(bool(by_application.get(app.id)) for app in applications)
        summary = ResponseSummary(
            new_responses=sum(not mail.read for app in applications for mail in by_application.get(app.id, [])),
            received=received_count, awaiting=len(applications) - received_count,
        )
        filtered = [
            row for row in rows
            if (status == ResponseFilter.ALL
                or (status == ResponseFilter.RECEIVED and row.response is not None)
                or (status == ResponseFilter.AWAITING and row.response is None))
            and matches(
                search, row.job.title, row.job.company,
                row.response.subject if row.response else "",
                row.response.sender if row.response else "",
            )
        ]
        filtered.sort(
            key=lambda row: (row.response.received_at if row.response else (row.application.applied_at or row.application.created_at),
                             row.response.id if row.response else row.application.id),
            reverse=True,
        )
        return ResponsePage(**paginate(filtered, limit, offset), summary=summary)

    def response(self, response_id: str) -> EmployerResponse:
        response = self.repo.get_response(response_id)
        if response is None:
            raise not_found("Response")
        return response

    def mark_response(self, response_id: str, read: bool) -> EmployerResponse:
        with self.repo.transaction():
            response = self.response(response_id)
            updated = response.model_copy(update={"read": read})
            self.repo.save_response(updated)
            return updated
