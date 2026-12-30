from fastapi import APIRouter

from . import applications, dashboard, jobs, preferences, responses, system

router = APIRouter(prefix="/api/v1")
for module in (system, dashboard, jobs, applications, responses, preferences):
    router.include_router(module.router)
