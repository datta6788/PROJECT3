from typing import Annotated, Literal

from pydantic import Field, StrictBool, StringConstraints, model_validator

from .common import APIModel, PatchModel

JobType = Literal["Any", "Full-time", "Part-time", "Internship", "Contract"]
WorkMode = Literal["Any", "Remote", "Hybrid", "On-site"]
DailyLimit = Annotated[int, Field(strict=True, ge=1, le=1000)]
Roles = Annotated[str, StringConstraints(strict=True, strip_whitespace=True, max_length=2000)]
TimeText = Annotated[str, StringConstraints(strict=True, pattern=r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$|^$")]


class UserSettings(APIModel):
    roles: Roles = "Data Analyst, Software Developer"
    job_type: JobType = "Any"
    work_mode: WorkMode = "Any"
    daily_limit: DailyLimit = 25
    collection_scheduled: StrictBool = True
    collection_time: TimeText = "10:00"
    application_scheduled: StrictBool = False
    application_time: TimeText = "14:00"

    @model_validator(mode="after")
    def validate_enabled_schedules(self):
        if self.collection_scheduled and not self.collection_time:
            raise ValueError("Choose a valid job collection activation time.")
        if self.application_scheduled and not self.application_time:
            raise ValueError("Choose a valid application activation time.")
        return self


class SettingsPatch(PatchModel):
    roles: Roles | None = None
    job_type: JobType | None = None
    work_mode: WorkMode | None = None
    daily_limit: DailyLimit | None = None
    collection_scheduled: StrictBool | None = None
    collection_time: TimeText | None = None
    application_scheduled: StrictBool | None = None
    application_time: TimeText | None = None
