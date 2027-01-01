"""Process-local demo storage. There is intentionally no persistence yet."""
from contextlib import contextmanager
from threading import RLock

from app.schemas.applications import Application, ApprovalRecord
from app.schemas.jobs import Job
from app.schemas.profile import Profile
from app.schemas.responses import EmployerResponse
from app.schemas.settings import UserSettings


class MemoryRepository:
    storage = "memory"

    def check_health(self):
        return None
    def __init__(
        self, jobs: list[Job], applications: list[Application],
        responses: list[EmployerResponse], profile: Profile, settings: UserSettings
    ):
        self._lock = RLock()
        self._jobs = {job.id: job.model_copy(deep=True) for job in jobs}
        self._applications = {app.id: app.model_copy(deep=True) for app in applications}
        self._responses = {response.id: response.model_copy(deep=True) for response in responses}
        self._profile = profile.model_copy(deep=True)
        self._settings = settings.model_copy(deep=True)
        self._approvals: dict[str, ApprovalRecord] = {}

    @contextmanager
    def transaction(self):
        # Service-level read/check/write sequences are atomic within one process.
        with self._lock:
            yield

    def list_jobs(self) -> list[Job]:
        with self._lock:
            return [job.model_copy(deep=True) for job in self._jobs.values()]

    def get_job(self, job_id: str) -> Job | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return job.model_copy(deep=True) if job else None

    def list_applications(self) -> list[Application]:
        with self._lock:
            return [app.model_copy(deep=True) for app in self._applications.values()]

    def get_application(self, application_id: str) -> Application | None:
        with self._lock:
            app = self._applications.get(application_id)
            return app.model_copy(deep=True) if app else None

    def save_application(self, application: Application) -> None:
        with self._lock:
            self._applications[application.id] = application.model_copy(deep=True)

    def get_approval(self, application_id: str) -> ApprovalRecord | None:
        with self._lock:
            approval = self._approvals.get(application_id)
            return approval.model_copy(deep=True) if approval else None

    def save_approval(self, application: Application, approval: ApprovalRecord) -> None:
        with self._lock:
            self._applications[application.id] = application.model_copy(deep=True)
            self._approvals[application.id] = approval.model_copy(deep=True)

    def list_responses(self) -> list[EmployerResponse]:
        with self._lock:
            return [response.model_copy(deep=True) for response in self._responses.values()]

    def get_response(self, response_id: str) -> EmployerResponse | None:
        with self._lock:
            response = self._responses.get(response_id)
            return response.model_copy(deep=True) if response else None

    def save_response(self, response: EmployerResponse) -> None:
        with self._lock:
            self._responses[response.id] = response.model_copy(deep=True)

    def get_profile(self) -> Profile:
        with self._lock:
            return self._profile.model_copy(deep=True)

    def save_profile(self, profile: Profile) -> None:
        with self._lock:
            self._profile = profile.model_copy(deep=True)

    def get_settings(self) -> UserSettings:
        with self._lock:
            return self._settings.model_copy(deep=True)

    def save_settings(self, settings: UserSettings) -> None:
        with self._lock:
            self._settings = settings.model_copy(deep=True)

    def get_collection(self):
        from copy import deepcopy
        return deepcopy(getattr(self, "_collection", {}))

    def save_collection(self, data):
        from copy import deepcopy
        self._collection = deepcopy(data)

    def save_job(self, job):
        with self._lock:
            self._jobs[job.id] = job.model_copy(deep=True)
