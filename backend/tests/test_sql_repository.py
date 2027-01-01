"""Repository contract tests: offline SQLite, opt-in real PostgreSQL + Alembic.

The PostgreSQL variant creates and removes only a unique test schema; it never
seeds or changes actual workspace tables. The SQLite variant is not a substitute
for PostgreSQL integration tests.
"""
import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.schema import CreateSchema, DropSchema

from app.core.config import AppConfig
from app.core.errors import DomainError
from app.db.models import Base
from app.main import create_app
from app.repositories.seed import seed_repository
from app.repositories.sql import SQLRepository
from test_api import BASE, Client, NOW


@pytest.fixture(params=["sqlite", "postgresql"])
def engine(request, tmp_path):
    if request.param == "sqlite":
        db = create_engine(f"sqlite:///{tmp_path / 'test.sqlite'}")

        @event.listens_for(db, "connect")
        def enable_foreign_keys(connection, record):
            connection.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(db)
        try:
            yield db
        finally:
            db.dispose()
        return

    if os.getenv("WYJ_RUN_POSTGRES_TESTS") != "1":
        pytest.skip("Set WYJ_RUN_POSTGRES_TESTS=1 against the local Compose database")

    from app.db.bootstrap import migrate
    from app.db.connection import database_engine

    config = AppConfig(storage="postgresql")
    admin = database_engine(config)
    schema = "wyj_test_" + uuid4().hex
    # Generated identifier, quoted by SQLAlchemy, never an existing schema.
    with admin.begin() as connection:
        connection.execute(CreateSchema(schema))
    db = create_engine(admin.url, pool_pre_ping=True, hide_parameters=True,
                       connect_args={"connect_timeout": 5, "options": f"-c search_path={schema}"})
    try:
        migrate(db)
        yield db
    finally:
        db.dispose()
        with admin.begin() as connection:
            connection.execute(DropSchema(schema, cascade=True))
        admin.dispose()


@pytest.fixture
def repo(engine):
    repository = SQLRepository(engine)
    assert repository.seed_once(seed_repository(NOW, ZoneInfo("Asia/Kolkata")))
    return repository


def api(repo):
    return Client(create_app(config=AppConfig(storage="memory"), repo=repo, clock=lambda: NOW))


def test_schema_and_seed(repo, engine):
    assert set(Base.metadata.tables) <= set(inspect(engine).get_table_names())
    assert len(repo.list_jobs()) == 10
    assert len(repo.list_applications()) == 6
    assert len(repo.list_responses()) == 2
    assert repo.get_settings().daily_limit == 25
    assert api(repo).get(BASE + "/dashboard").json()["jobs"] == 7
    if engine.dialect.name == "postgresql":
        from app.db.bootstrap import migrate
        from alembic import command
        from alembic.config import Config
        from pathlib import Path
        migrate(engine)
        config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
        with engine.begin() as conn:
            assert conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "0002_collection"
            config.attributes["connection"] = conn
            command.check(config)


def test_changes_persist_across_repository_and_app_restart(repo, engine):
    client = api(repo)
    assert client.patch(BASE + "/profile", json={"name": "Demo Persistence"}).status_code == 200
    assert client.patch(BASE + "/settings", json={"dailyLimit": 42}).status_code == 200
    assert client.patch(BASE + "/responses/mail-1/read", json={"read": True}).status_code == 200
    # Dispose pool, reconstruct repository and application. Same DB, new sessions.
    engine.dispose()
    fresh = SQLRepository(engine)
    assert not fresh.seed_once(seed_repository(NOW, ZoneInfo("Asia/Kolkata")))
    other = api(fresh)
    assert other.get(BASE + "/profile").json()["name"] == "Demo Persistence"
    assert other.get(BASE + "/settings").json()["dailyLimit"] == 42
    assert other.get(BASE + "/responses/mail-1").json()["read"] is True
    assert len(fresh.list_jobs()) == 10


def test_approval_is_persistent_and_immutable(repo, engine):
    client = api(repo)
    url = BASE + "/applications/app-2"
    answer = client.patch(url + "/answer", json={"answer": "Demo answer"}).json()
    assert answer["application"]["status"] == "ready"
    token = answer["reviewToken"]
    client.patch(BASE + "/profile", json={"name": "Updated demo"})
    assert client.post(url + "/approve", json={"confirmed": True, "reviewToken": token}).status_code == 409
    review = client.get(url).json()
    approved = client.post(url + "/approve", json={"confirmed": True, "reviewToken": review["reviewToken"]})
    assert approved.status_code == 200
    assert approved.json()["application"]["status"] == "approved"
    assert approved.json()["application"]["appliedAt"] is None
    engine.dispose()
    fresh = api(SQLRepository(engine))
    assert fresh.get(url).json() == approved.json()
    fresh.patch(BASE + "/profile", json={"name": "Another name"})
    assert fresh.get(url).json() == approved.json()
    assert fresh.get(BASE + "/dashboard").json()["applied"] == 1
    assert fresh.post(url + "/approve", json={"confirmed": True, "reviewToken": review["reviewToken"]}).status_code == 409


def test_database_blocks_duplicate_and_unknown_job(repo):
    first = repo.get_application("app-1")
    with pytest.raises(DomainError) as dup:
        repo.save_application(first.model_copy(update={"id": "new-id"}))
    assert dup.value.status_code == 409
    with pytest.raises(DomainError) as fk:
        repo.save_application(first.model_copy(update={"id": "missing-job", "job_id": "not-found"}))
    assert fk.value.status_code == 409
    assert len(repo.list_applications()) == 6


def test_database_rejects_invalid_status_and_limit(repo):
    from app.schemas.applications import ApplicationStatus

    app = repo.get_application("app-3")
    with pytest.raises(DomainError):
        repo.save_application(app.model_copy(update={"status": ApplicationStatus.APPLIED}))
    with pytest.raises(DomainError):
        repo.save_settings(repo.get_settings().model_copy(update={"daily_limit": 0}))
    assert repo.get_application("app-3") == app
    assert repo.get_settings().daily_limit == 25


def test_transaction_rolls_back_all_writes(repo):
    original = repo.get_profile()
    with pytest.raises(RuntimeError):
        with repo.transaction():
            repo.save_profile(original.model_copy(update={"name": "Do not persist"}))
            repo.save_settings(repo.get_settings().model_copy(update={"daily_limit": 99}))
            raise RuntimeError("simulate failed unit of work")
    assert repo.get_profile() == original
    assert repo.get_settings().daily_limit == 25


def test_concurrent_preparation(repo, engine):
    # Independent repository instances in PostgreSQL prove the DB-level lock.
    repositories = [repo, SQLRepository(engine)] if engine.dialect.name == "postgresql" else [repo, repo]
    def prepare(repository):
        return api(repository).post(BASE + "/applications", json={"jobId": "job-5"}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(prepare, repositories)) == [201, 409]
    assert len(repo.list_applications()) == 7


def test_response_and_job_filters(repo):
    client = api(repo)
    jobs = client.get(BASE + "/jobs", params={"workMode": "Remote", "search": "python"}).json()
    assert jobs["total"] == 3
    assert client.get(BASE + "/responses", params={"status": "awaiting"}).json()["total"] == 1
    assert client.patch(BASE + "/responses/mail-1/read", json={"read": True}).status_code == 200
    assert client.get(BASE + "/dashboard").json()["newResponses"] == 0


def test_health_of_unseeded_database(engine):
    client = api(SQLRepository(engine))
    assert client.get(BASE + "/health").status_code == 503
