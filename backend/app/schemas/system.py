from datetime import date
from enum import StrEnum
from typing import Literal

from .common import APIModel


class DashboardStats(APIModel):
    day: date
    timezone: str
    jobs: int
    applied: int
    pending: int
    new_responses: int
    todays_responses: int


class Engine(StrEnum):
    COLLECTION = "collection"
    APPLICATION = "application"


class EngineState(APIModel):
    engine: Engine
    status: Literal["not_connected"] = "not_connected"
    running: Literal[False] = False


class Health(APIModel):
    status: Literal["healthy"] = "healthy"
    mode: Literal["demo"] = "demo"
    storage: Literal["memory", "postgresql"] = "memory"
