from fastapi import APIRouter

from app.api.dependencies import Services
from app.schemas.profile import Profile, ProfilePatch
from app.schemas.settings import UserSettings, SettingsPatch

router = APIRouter()


@router.get("/profile", response_model=Profile, tags=["Profile"])
def profile(services: Services):
    return services.preferences.profile()


@router.patch("/profile", response_model=Profile, tags=["Profile"])
def update_profile(body: ProfilePatch, services: Services):
    return services.preferences.update_profile(body)


@router.get("/settings", response_model=UserSettings, tags=["Settings"])
def settings(services: Services):
    return services.preferences.settings()


@router.patch("/settings", response_model=UserSettings, tags=["Settings"])
def update_settings(body: SettingsPatch, services: Services):
    return services.preferences.update_settings(body)
