from pydantic import AwareDatetime, Field

from .common import APIModel, Identifier


class Job(APIModel):
    id: Identifier
    title: str
    company: str
    location: str
    type: str
    work_mode: str
    source: str
    collected_at: AwareDatetime
    salary: str
    experience: str
    description: str
    skills: list[str] = Field(default_factory=list)
    application_url: str | None = None
