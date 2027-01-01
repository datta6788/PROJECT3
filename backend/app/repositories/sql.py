"""SQL-backed repository. Service transactions share one SQLAlchemy session."""
from contextlib import contextmanager
from threading import RLock, local

from sqlalchemy import select, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import DomainError
from app.db.models import CollectionRow, ApplicationRow, ApprovalRow, JobRow, ProfileRow, ResponseRow, SettingsRow
from app.schemas.applications import Application, ApprovalRecord
from app.schemas.jobs import Job
from app.schemas.profile import Profile
from app.schemas.responses import EmployerResponse
from app.schemas.settings import UserSettings

PROFILE_ID = 1
# Single-workspace transaction lock; all repository instances use the same key.
WORKSPACE_LOCK = 782010001


def to_schema(row, schema):
    return schema.model_validate({field: getattr(row, field) for field in schema.model_fields})


class SQLRepository:
    storage = "postgresql"

    def __init__(self, engine: Engine):
        self.engine = engine
        self._sessions = sessionmaker(bind=engine, expire_on_commit=False)
        self._local = local()
        self._test_lock = RLock()

    @property
    def session(self) -> Session:
        return self._local.session

    @contextmanager
    def transaction(self):
        if getattr(self._local, "session", None) is not None:
            yield
            return
        # PostgreSQL lock is transaction-scoped across connections/processes.
        # SQLite is used ONLY for offline tests, with a per-instance lock.
        with self._test_lock, self._sessions() as session:
            self._local.session = session
            try:
                with session.begin():
                    if self.engine.dialect.name == "postgresql":
                        session.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": WORKSPACE_LOCK})
                    yield
            except IntegrityError as exc:
                # Do not expose DB internals or private row values to API clients.
                raise DomainError(409, "Database constraint prevented the change.") from exc
            except SQLAlchemyError as exc:
                raise DomainError(503, "Database is temporarily unavailable.") from exc
            finally:
                del self._local.session

    def _list(self, row_type, schema):
        with self.transaction():
            return [to_schema(row, schema) for row in self.session.scalars(select(row_type)).all()]

    def _get(self, row_type, key, schema):
        with self.transaction():
            row = self.session.get(row_type, key)
            return to_schema(row, schema) if row is not None else None

    def _save(self, row_type, values):
        with self.transaction():
            self.session.merge(row_type(**values))
            self.session.flush()

    def list_jobs(self):
        return self._list(JobRow, Job)

    def get_job(self, job_id):
        return self._get(JobRow, job_id, Job)

    def list_applications(self):
        return self._list(ApplicationRow, Application)

    def get_application(self, application_id):
        return self._get(ApplicationRow, application_id, Application)

    def save_application(self, application):
        self._save(ApplicationRow, {"profile_id": PROFILE_ID, **application.model_dump(), "status": application.status.value})

    def get_approval(self, application_id):
        return self._get(ApprovalRow, application_id, ApprovalRecord)

    def save_approval(self, application, approval):
        with self.transaction():
            self.save_application(application)
            # A primary key prevents overwriting an existing approval via insert.
            self.session.add(ApprovalRow(
                application_id=application.id, review_token=approval.review_token,
                approved_at=approval.approved_at, mode=approval.mode,
                snapshot=approval.snapshot.model_dump(mode="json"),
            ))
            self.session.flush()

    def list_responses(self):
        return self._list(ResponseRow, EmployerResponse)

    def get_response(self, response_id):
        return self._get(ResponseRow, response_id, EmployerResponse)

    def save_response(self, response):
        self._save(ResponseRow, response.model_dump())

    def get_profile(self):
        profile = self._get(ProfileRow, PROFILE_ID, Profile)
        if profile is None:
            raise DomainError(503, "Database has not been initialized.")
        return profile

    def save_profile(self, profile):
        self._save(ProfileRow, {"id": PROFILE_ID, **profile.model_dump()})

    def get_settings(self):
        settings = self._get(SettingsRow, PROFILE_ID, UserSettings)
        if settings is None:
            raise DomainError(503, "Database has not been initialized.")
        return settings

    def save_settings(self, settings):
        self._save(SettingsRow, {"profile_id": PROFILE_ID, **settings.model_dump()})

    def seed_once(self, fixtures):
        """Initialize only a pristine workspace, never reset or refresh existing data."""
        with self.transaction():
            if self.session.get(ProfileRow, PROFILE_ID) is not None:
                self.get_settings()  # Fail rather than silently repair a broken workspace.
                return False
            if self.session.scalar(select(JobRow.id).limit(1)) is not None:
                raise DomainError(503, "Database contains data but has no workspace profile.")
            self.save_profile(fixtures.get_profile())
            self.save_settings(fixtures.get_settings())
            self.session.add_all(JobRow(**job.model_dump()) for job in fixtures.list_jobs())
            self.session.flush()
            for application in fixtures.list_applications():
                self.save_application(application)
            for response in fixtures.list_responses():
                self.save_response(response)
            return True

    def check_health(self):
        # Check the actual connection and initialized workspace. Do not call a
        # seed routine on health requests or fall back to temporary storage.
        self.get_profile()
        self.get_settings()

    def get_collection(self):
        with self.transaction():
            row = self.session.get(CollectionRow, 1)
            return dict(row.data) if row else {}

    def save_collection(self, data):
        self._save(CollectionRow, {"id": 1, "data": data})

    def save_job(self, job):
        self._save(JobRow, job.model_dump())
