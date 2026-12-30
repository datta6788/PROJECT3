"""Initial persistent workspace schema.

Revision ID: 0001_initial
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    json_data = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
    tz = sa.DateTime(timezone=True)
    op.create_table(
        "profiles",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=False),
        *[sa.Column(name, sa.String(256), nullable=False) for name in
          ("name", "email", "phone", "location", "degree", "experience", "resume_name")],
        sa.Column("graduation_year", sa.String(4), nullable=False),
        *[sa.Column(name, sa.String(2048), nullable=False) for name in ("linkedin", "github", "portfolio")],
        sa.CheckConstraint("id = 1", name="ck_profiles_single_workspace"),
    )
    op.create_table(
        "settings",
        sa.Column("profile_id", sa.Integer(), sa.ForeignKey("profiles.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("roles", sa.Text(), nullable=False),
        sa.Column("job_type", sa.String(20), nullable=False),
        sa.Column("work_mode", sa.String(20), nullable=False),
        sa.Column("daily_limit", sa.Integer(), nullable=False),
        sa.Column("collection_scheduled", sa.Boolean(), nullable=False),
        sa.Column("collection_time", sa.String(5), nullable=False),
        sa.Column("application_scheduled", sa.Boolean(), nullable=False),
        sa.Column("application_time", sa.String(5), nullable=False),
        sa.CheckConstraint("daily_limit BETWEEN 1 AND 1000", name="ck_settings_daily_limit"),
        sa.CheckConstraint("job_type IN ('Any', 'Full-time', 'Part-time', 'Internship', 'Contract')", name="ck_settings_job_type"),
        sa.CheckConstraint("work_mode IN ('Any', 'Remote', 'Hybrid', 'On-site')", name="ck_settings_work_mode"),
        sa.CheckConstraint("NOT collection_scheduled OR collection_time <> ''", name="ck_settings_collection_time"),
        sa.CheckConstraint("NOT application_scheduled OR application_time <> ''", name="ck_settings_application_time"),
    )
    op.create_table(
        "jobs",
        sa.Column("id", sa.String(128), primary_key=True),
        *[sa.Column(name, sa.Text(), nullable=False) for name in
          ("title", "company", "location", "source", "salary", "experience", "description")],
        sa.Column("type", sa.String(40), nullable=False),
        sa.Column("work_mode", sa.String(40), nullable=False),
        sa.Column("collected_at", tz, nullable=False),
        sa.Column("skills", json_data, nullable=False),
        sa.Column("application_url", sa.Text(), nullable=True),
    )
    op.create_index("ix_jobs_collected_at", "jobs", ["collected_at"])
    op.create_table(
        "applications",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("profile_id", sa.Integer(), sa.ForeignKey("profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("job_id", sa.String(128), sa.ForeignKey("jobs.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", tz, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("missing_question", sa.Text(), nullable=True),
        sa.Column("answer", sa.Text(), nullable=True),
        sa.Column("approved_at", tz, nullable=True),
        sa.Column("applied_at", tz, nullable=True),
        sa.UniqueConstraint("profile_id", "job_id", name="uq_applications_profile_job"),
        sa.CheckConstraint("status IN ('pending', 'ready', 'approved', 'applied')", name="ck_applications_status"),
        sa.CheckConstraint("(status = 'applied' AND applied_at IS NOT NULL) OR (status <> 'applied' AND applied_at IS NULL)", name="ck_applications_applied_at"),
        sa.CheckConstraint("status <> 'approved' OR approved_at IS NOT NULL", name="ck_applications_approved_at"),
        sa.CheckConstraint("status NOT IN ('pending', 'ready') OR approved_at IS NULL", name="ck_applications_unapproved"),
    )
    op.create_index("ix_applications_status_created_at", "applications", ["status", "created_at"])
    op.create_index("ix_applications_applied_at", "applications", ["applied_at"])
    op.create_table(
        "application_approvals",
        sa.Column("application_id", sa.String(128), sa.ForeignKey("applications.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("review_token", sa.String(64), nullable=False),
        sa.Column("approved_at", tz, nullable=False),
        sa.Column("mode", sa.String(16), nullable=False),
        sa.Column("snapshot", json_data, nullable=False),
        sa.CheckConstraint("mode = 'demo'", name="ck_approvals_demo_mode"),
    )
    op.create_table(
        "employer_responses",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("application_id", sa.String(128), sa.ForeignKey("applications.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("subject", sa.Text(), nullable=False),
        sa.Column("sender", sa.Text(), nullable=False),
        sa.Column("received_at", tz, nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("read", sa.Boolean(), nullable=False),
        sa.Column("original_url", sa.Text(), nullable=True),
    )
    op.create_index("ix_responses_application_id", "employer_responses", ["application_id"])
    op.create_index("ix_responses_received_at", "employer_responses", ["received_at"])


def downgrade():
    # Downgrading the initial schema deletes its data. Never run against a
    # populated workspace without a verified backup and explicit intent.
    for table in ("employer_responses", "application_approvals", "applications", "jobs", "settings", "profiles"):
        op.drop_table(table)
