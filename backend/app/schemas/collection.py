from typing import Annotated

from pydantic import Field, StrictBool, StringConstraints, model_validator

from .common import APIModel


class CollectionSettings(APIModel):
    location: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)] = 'Hyderabad'
    minimum_salary: int = Field(default=0, ge=0, le=100000000, strict=True)
    radius: str = Field(default='0', pattern=r'^(0|4|8|16|26|40|80)$')
    scheduled: StrictBool = False
    start_time: str = Field(default='09:00', pattern=r'^(?:[01]\d|2[0-3]):[0-5]\d$')
    stop_time: str = Field(default='18:00', pattern=r'^(?:[01]\d|2[0-3]):[0-5]\d$')
    interval_minutes: int = Field(default=60, ge=5, le=1440, strict=True)
    max_pages: int = Field(default=2, ge=1, le=10, strict=True)

    @model_validator(mode='after')
    def distinct_times(self):
        if self.start_time == self.stop_time:
            raise ValueError('Choose different start and stop times.')
        return self
