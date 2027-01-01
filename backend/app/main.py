"""FastAPI entry point. This is an isolated, personal demo, not a public SaaS API."""
from zoneinfo import ZoneInfo
from contextlib import asynccontextmanager
from app.services.collection import CollectionService

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import router
from app.core.clock import Clock, utc_now
from app.core.config import AppConfig
from app.core.errors import DomainError
from app.repositories.base import Repository
from app.repositories.seed import seed_repository
from app.services.workspace import WorkspaceServices


def create_app(config: AppConfig | None = None, repo: Repository | None = None, clock: Clock = utc_now) -> FastAPI:
    config = config if config is not None else AppConfig()
    zone = ZoneInfo(config.timezone)
    if repo is None:
        if config.storage == "postgresql":
            from app.db.connection import database_engine
            from app.repositories.sql import SQLRepository
            repo = SQLRepository(database_engine(config))
        else:
            repo = seed_repository(clock(), zone)
    collector = CollectionService(repo, config, clock, zone)
    @asynccontextmanager
    async def lifespan(app):
        collector.startup()
        yield
        collector.close()
    app = FastAPI(lifespan=lifespan, title="WrapYourJob API", version="0.2.0", description="Local demo backend. No live scraping, email access or employer submissions.")
    app.state.collector = collector
    app.state.repository = repo
    app.state.services = WorkspaceServices.create(repo, clock, zone)
    app.add_middleware(CORSMiddleware, allow_origins=config.allowed_origins,
                       allow_methods=["GET", "POST", "PATCH", "PUT"], allow_headers=["Content-Type"],
                       allow_credentials=False)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=config.allowed_hosts)

    @app.exception_handler(DomainError)
    async def domain_error(request: Request, exc: DomainError):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    app.include_router(router)
    return app


app = create_app()
