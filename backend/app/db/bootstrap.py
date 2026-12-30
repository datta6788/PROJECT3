"""Apply schema migrations and seed fictional data once before starting the API."""
from pathlib import Path
from zoneinfo import ZoneInfo

from sqlalchemy import text

from app.core.clock import utc_now
from app.core.config import AppConfig
from app.db.connection import database_engine
from app.repositories.seed import seed_repository
from app.repositories.sql import SQLRepository, WORKSPACE_LOCK


def migrate(engine):
    from alembic import command
    from alembic.config import Config

    config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
    with engine.begin() as connection:
        if engine.dialect.name == "postgresql":
            connection.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": WORKSPACE_LOCK})
        config.attributes["connection"] = connection
        command.upgrade(config, "head")


def main():
    config = AppConfig()
    if config.storage != "postgresql":
        raise SystemExit("Set WYJ_STORAGE=postgresql before running database bootstrap.")
    engine = database_engine(config)
    try:
        migrate(engine)
        created = SQLRepository(engine).seed_once(seed_repository(utc_now(), ZoneInfo(config.timezone)))
        print("PostgreSQL schema ready; " + ("demo workspace initialized." if created else "existing workspace preserved."))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
