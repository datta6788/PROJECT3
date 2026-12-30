"""Common JSON conventions shared by all API models."""
from typing import Annotated, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from pydantic.alias_generators import to_camel

T = TypeVar("T")
ShortText = Annotated[str, StringConstraints(strict=True, strip_whitespace=True, max_length=256)]
Identifier = Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=128)]


class APIModel(BaseModel):
    # Python uses snake_case; HTTP payloads use camelCase to match React/TypeScript.
    model_config = ConfigDict(
        alias_generator=to_camel, validate_by_name=True, validate_by_alias=True,
        extra="forbid", str_strip_whitespace=True,
    )


class PatchModel(APIModel):
    """Omitted values preserve stored values; explicit null is not a deletion."""

    @model_validator(mode="after")
    def no_explicit_nulls(self):
        if any(getattr(self, key) is None for key in self.model_fields_set):
            raise ValueError("Omit unchanged fields instead of sending null.")
        return self


class Page(APIModel, Generic[T]):
    items: list[T]
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)
