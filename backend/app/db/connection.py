"""Construct the PostgreSQL engine without logging or interpolating passwords."""
from sqlalchemy import URL, create_engine
from sqlalchemy.engine import Engine

from app.core.config import AppConfig


def database_engine(config: AppConfig) -> Engine:
    if config.db_password is None or not config.db_password.get_secret_value():
        raise ValueError("WYJ_DB_PASSWORD is required for PostgreSQL")
    url = URL.create(
        "postgresql+psycopg", username=config.db_user,
        password=config.db_password.get_secret_value(), host=config.db_host,
        port=config.db_port, database=config.db_name,
    )
    return create_engine(url, pool_pre_ping=True, hide_parameters=True,
                         connect_args={"connect_timeout": 5})
