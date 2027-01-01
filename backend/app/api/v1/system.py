from typing import Literal

from fastapi import APIRouter, Request, BackgroundTasks
from app.schemas.collection import CollectionSettings

from app.core.errors import DomainError
from app.schemas.system import Engine, EngineState, Health

router = APIRouter(tags=["System"])


@router.get("/health", response_model=Health)
def health(request: Request):
    repo = request.app.state.repository
    repo.check_health()
    return Health(storage=repo.storage)


@router.get("/engines", response_model=list[EngineState])
def engines(request: Request):
    states = [EngineState(engine=engine) for engine in Engine]
    if request.app.state.collector.config.jooble_api_key:
        current = request.app.state.collector.status()
        states[0] = EngineState(engine=Engine.COLLECTION, status='running' if current['running'] else 'idle', running=current['running'])
    return states


@router.post("/engines/{engine}/{action}", status_code=501)
def change_engine(engine: Engine, action: Literal["start", "stop"]):
    raise DomainError(501, f"{engine.value.capitalize()} engine is not connected. Cannot {action} it.")


@router.get("/collection")
def collection(request: Request):
    return request.app.state.collector.status()


@router.put("/collection/settings")
def collection_settings(body: CollectionSettings, request: Request):
    return request.app.state.collector.configure(body)


@router.post("/collection/start", status_code=202)
def start_collection(request: Request, background: BackgroundTasks):
    collector = request.app.state.collector
    run_id = collector.begin()
    background.add_task(collector.execute, run_id)
    return {"runId": run_id}


@router.post("/collection/stop")
def stop_collection(request: Request):
    return request.app.state.collector.stop()
