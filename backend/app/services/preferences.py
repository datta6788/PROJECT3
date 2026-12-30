"""Update profile and settings atomically; validate PATCH against merged state."""
from pydantic import ValidationError

from app.core.errors import DomainError
from app.repositories.base import Repository
from app.schemas.profile import Profile, ProfilePatch
from app.schemas.settings import SettingsPatch, UserSettings


class PreferenceService:
    def __init__(self, repo: Repository):
        self.repo = repo

    def profile(self) -> Profile:
        return self.repo.get_profile()

    def update_profile(self, patch: ProfilePatch) -> Profile:
        with self.repo.transaction():
            current = self.repo.get_profile()
            merged = {**current.model_dump(), **patch.model_dump(exclude_unset=True)}
            try:
                updated = Profile.model_validate(merged)
            except ValidationError as exc:
                raise DomainError(422, "Invalid profile data.") from exc
            self.repo.save_profile(updated)
            return updated

    def settings(self) -> UserSettings:
        return self.repo.get_settings()

    def update_settings(self, patch: SettingsPatch) -> UserSettings:
        with self.repo.transaction():
            current = self.repo.get_settings()
            merged = {**current.model_dump(), **patch.model_dump(exclude_unset=True)}
            try:
                updated = UserSettings.model_validate(merged)
            except ValidationError as exc:
                errors = exc.errors(include_context=False, include_input=False, include_url=False)
                raise DomainError(422, errors[0]["msg"]) from exc
            self.repo.save_settings(updated)
            return updated
