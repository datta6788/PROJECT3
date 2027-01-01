"""SQLAlchemy models for the local, single-profile WYJ workspace."""
from datetime import UTC, datetime

from sqlalchemy import (
    Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, JSON,
    String, Text, UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import TypeDecorator

JSONData = JSON().with_variant(JSONB(), "postgresql")


class UTCDateTime(TypeDecorator):
    """Use timezone-aware PostgreSQL timestamps; normalize SQLite test values."""
    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("A timezone-aware timestamp is required")
        return value.astimezone(UTC)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


class Base(DeclarativeBase):
    pass


class ProfileRow(Base):
    __tablename__ = "profiles"
    __table_args__ = (CheckConstraint("id = 1", name="ck_profiles_single_workspace"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(String(256))
    email: Mapped[str] = mapped_column(String(256))
    phone: Mapped[str] = mapped_column(String(256))
    location: Mapped[str] = mapped_column(String(256))
    degree: Mapped[str] = mapped_column(String(256))
    graduation_year: Mapped[str] = mapped_column(String(4))
    experience: Mapped[str] = mapped_column(String(256))
    linkedin: Mapped[str] = mapped_column(String(2048))
    github: Mapped[str] = mapped_column(String(2048))
    portfolio: Mapped[str] = mapped_column(String(2048))
    resume_name: Mapped[str] = mapped_column(String(256))


class SettingsRow(Base):
    __tablename__ = "settings"
    __table_args__ = (
        CheckConstraint("daily_limit BETWEEN 1 AND 1000", name="ck_settings_daily_limit"),
        CheckConstraint("job_type IN ('Any', 'Full-time', 'Part-time', 'Internship', 'Contract')", name="ck_settings_job_type"),
        CheckConstraint("work_mode IN ('Any', 'Remote', 'Hybrid', 'On-site')", name="ck_settings_work_mode"),
        CheckConstraint("NOT collection_scheduled OR collection_time <> ''", name="ck_settings_collection_time"),
        CheckConstraint("NOT application_scheduled OR application_time <> ''", name="ck_settings_application_time"),
    )

    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="RESTRICT"), primary_key=True)
    roles: Mapped[str] = mapped_column(Text)
    job_type: Mapped[str] = mapped_column(String(20))
    work_mode: Mapped[str] = mapped_column(String(20))
    daily_limit: Mapped[int] = mapped_column(Integer)
    collection_scheduled: Mapped[bool] = mapped_column(Boolean)
    collection_time: Mapped[str] = mapped_column(String(5))
    application_scheduled: Mapped[bool] = mapped_column(Boolean)
    application_time: Mapped[str] = mapped_column(String(5))


class JobRow(Base):
    __tablename__ = "jobs"
    __table_args__ = (Index("ix_jobs_collected_at", "collected_at"),)

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    company: Mapped[str] = mapped_column(Text)
    location: Mapped[str] = mapped_column(Text)
    type: Mapped[str] = mapped_column(String(40))
    work_mode: Mapped[str] = mapped_column(String(40))
    source: Mapped[str] = mapped_column(Text)
    collected_at: Mapped[datetime] = mapped_column(UTCDateTime())
    salary: Mapped[str] = mapped_column(Text)
    experience: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text)
    skills: Mapped[list[str]] = mapped_column(JSONData)
    application_url: Mapped[str | None] = mapped_column(Text)


class ApplicationRow(Base):
    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint("profile_id", "job_id", name="uq_applications_profile_job"),
        CheckConstraint("status IN ('pending', 'ready', 'approved', 'applied')", name="ck_applications_status"),
        CheckConstraint("(status = 'applied' AND applied_at IS NOT NULL) OR (status <> 'applied' AND applied_at IS NULL)", name="ck_applications_applied_at"),
        CheckConstraint("status <> 'approved' OR approved_at IS NOT NULL", name="ck_applications_approved_at"),
        CheckConstraint("status NOT IN ('pending', 'ready') OR approved_at IS NULL", name="ck_applications_unapproved"),
        Index("ix_applications_status_created_at", "status", "created_at"),
        Index("ix_applications_applied_at", "applied_at"),
    )

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="RESTRICT"))
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id", ondelete="RESTRICT"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime())
    status: Mapped[str] = mapped_column(String(16))
    missing_question: Mapped[str | None] = mapped_column(Text)
    answer: Mapped[str | None] = mapped_column(Text)
    approved_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    applied_at: Mapped[datetime | None] = mapped_column(UTCDateTime())


class ApprovalRow(Base):
    __tablename__ = "application_approvals"
    __table_args__ = (CheckConstraint("mode = 'demo'", name="ck_approvals_demo_mode"),)

    application_id: Mapped[str] = mapped_column(ForeignKey("applications.id", ondelete="RESTRICT"), primary_key=True)
    review_token: Mapped[str] = mapped_column(String(64))
    approved_at: Mapped[datetime] = mapped_column(UTCDateTime())
    mode: Mapped[str] = mapped_column(String(16))
    snapshot: Mapped[dict] = mapped_column(JSONData)


class ResponseRow(Base):
    __tablename__ = "employer_responses"
    __table_args__ = (
        Index("ix_responses_application_id", "application_id"),
        Index("ix_responses_received_at", "received_at"),
    )

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    application_id: Mapped[str] = mapped_column(ForeignKey("applications.id", ondelete="RESTRICT"))
    subject: Mapped[str] = mapped_column(Text)
    sender: Mapped[str] = mapped_column(Text)
    received_at: Mapped[datetime] = mapped_column(UTCDateTime())
    body: Mapped[str] = mapped_column(Text)
    read: Mapped[bool] = mapped_column(Boolean)
    original_url: Mapped[str | None] = mapped_column(Text)


class CollectionRow(Base):
    __tablename__ = "collection_state"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    data: Mapped[dict] = mapped_column(JSONData)
