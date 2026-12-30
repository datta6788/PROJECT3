from dataclasses import dataclass
from zoneinfo import ZoneInfo

from app.core.clock import Clock
from app.repositories.base import Repository

from .applications import ApplicationService
from .preferences import PreferenceService
from .queries import QueryService


@dataclass(frozen=True)
class WorkspaceServices:
    queries: QueryService
    applications: ApplicationService
    preferences: PreferenceService

    @classmethod
    def create(cls, repo: Repository, clock: Clock, zone: ZoneInfo):
        return cls(
            queries=QueryService(repo, clock, zone),
            applications=ApplicationService(repo, clock),
            preferences=PreferenceService(repo),
        )
