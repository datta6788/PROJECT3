"""Demo application preparation and approval. Never contacts employers."""
import hashlib
import json
from datetime import UTC
from hmac import compare_digest
from uuid import uuid4

from app.core.clock import Clock
from app.core.errors import DomainError, conflict, not_found
from app.repositories.base import Repository
from app.schemas.applications import (
    Application, ApplicationDetail, ApplicationStatus, ApprovalRecord, ReviewSnapshot,
)


def review_token(snapshot: ReviewSnapshot) -> str:
    # A deterministic content version, not a password or authentication token.
    # Its purpose is to reject approvals of content that has since changed.
    body = json.dumps(snapshot.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


class ApplicationService:
    def __init__(self, repo: Repository, clock: Clock):
        self.repo = repo
        self.clock = clock

    def _get(self, application_id: str) -> Application:
        application = self.repo.get_application(application_id)
        if application is None:
            raise not_found("Application")
        return application

    def _snapshot(self, application: Application) -> ReviewSnapshot:
        job = self.repo.get_job(application.job_id)
        if job is None:
            raise not_found("Job")
        return ReviewSnapshot(
            application_id=application.id, job=job, profile=self.repo.get_profile(),
            missing_question=application.missing_question, answer=application.answer,
        )

    def _detail(self, application: Application) -> ApplicationDetail:
        approval = self.repo.get_approval(application.id)
        snapshot = approval.snapshot if approval else self._snapshot(application)
        return ApplicationDetail(
            application=application, job=snapshot.job, profile=snapshot.profile,
            review_token=review_token(snapshot) if application.status == ApplicationStatus.READY else None,
            approval=approval,
        )

    def detail(self, application_id: str) -> ApplicationDetail:
        with self.repo.transaction():
            return self._detail(self._get(application_id))

    def prepare(self, job_id: str) -> ApplicationDetail:
        with self.repo.transaction():
            if self.repo.get_job(job_id) is None:
                raise not_found("Job")
            if any(app.job_id == job_id for app in self.repo.list_applications()):
                raise conflict("An application for this job already exists.")
            # No live form analyzer in Phase 7. New demo applications can enter
            # review, but no one can submit them to an employer.
            application = Application(
                id=f"app-{uuid4()}", job_id=job_id, created_at=self.clock().astimezone(UTC),
                status=ApplicationStatus.READY,
            )
            self.repo.save_application(application)
            return self._detail(application)

    def answer(self, application_id: str, answer: str) -> ApplicationDetail:
        with self.repo.transaction():
            application = self._get(application_id)
            if application.status != ApplicationStatus.PENDING or not application.missing_question:
                raise conflict("Only a pending application with a missing question can accept an answer.")
            clean = answer.strip()
            if not clean:
                raise DomainError(422, "An answer cannot be blank.")
            updated = application.model_copy(update={"answer": clean, "status": ApplicationStatus.READY})
            self.repo.save_application(updated)
            return self._detail(updated)

    def approve(self, application_id: str, confirmed: bool, token: str) -> ApplicationDetail:
        with self.repo.transaction():
            application = self._get(application_id)
            if confirmed is not True:
                raise DomainError(422, "Explicit confirmation is required.")
            if application.status != ApplicationStatus.READY:
                raise conflict("Only an application ready for review can be approved.")
            if application.missing_question and not (application.answer or "").strip():
                raise conflict("Resolve missing information before approval.")
            snapshot = self._snapshot(application)
            current_token = review_token(snapshot)
            if not compare_digest(current_token, token):
                raise conflict("Review content has changed. Retrieve the latest review before approving.")
            approved_at = self.clock().astimezone(UTC)
            approval = ApprovalRecord(review_token=current_token, approved_at=approved_at, snapshot=snapshot)
            updated = application.model_copy(update={
                "status": ApplicationStatus.APPROVED, "approved_at": approved_at,
            })
            # Approval is a demo record, never a submission or successful apply.
            self.repo.save_approval(updated, approval)
            return self._detail(updated)
