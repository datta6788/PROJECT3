"""Alembic environment; credentials are loaded from the same settings as the API."""
from alembic import context

from app.core.config import AppConfig
from app.db.connection import database_engine
from app.db.models import Base

config = context.config


def migrate(connection):
    context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    context.configure(dialect_name="postgresql", target_metadata=Base.metadata,
                      literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()
else:
    supplied = config.attributes.get("connection")
    if supplied is not None:
        migrate(supplied)
    else:
        engine = database_engine(AppConfig())
        try:
            with engine.begin() as connection:
                migrate(connection)
        finally:
            engine.dispose()
