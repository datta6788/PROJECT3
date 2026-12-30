from typing import Literal

from fastapi import APIRouter, Request

from app.core.errors import DomainError
from app.schemas.system import Engine, EngineState, Health

router = APIRouter(tags=["System"])


@router.get("/health", response_model=Health)
def health(request: Request):
    repo = request.app.state.repository
    repo.check_health()
    return Health(storage=repo.storage)


@router.get("/engines", response_model=list[EngineState])
def engines():
    return [EngineState(engine=engine) for engine in Engine]


@router.post("/engines/{engine}/{action}", status_code=501)
def change_engine(engine: Engine, action: Literal["start", "stop"]):
    raise DomainError(501, f"{engine.value.capitalize()} engine is not connected. Cannot {action} it.")
