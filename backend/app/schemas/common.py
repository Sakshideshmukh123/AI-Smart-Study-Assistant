"""Shapes shared by several areas."""

from typing import Annotated, ClassVar, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Priority = Literal["low", "medium", "high"]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
Tag = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]


def unique_tags(tags: list[str]) -> list[str]:
    return list({tag.casefold(): tag for tag in tags}.values())


class Page[T](BaseModel):
    items: list[T]
    total: int
    page: int
    page_size: int


class Saved(BaseModel):
    """Built from a database row."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID


class Patch(BaseModel):
    """A change to some fields. Left out means "keep". Only fields in `clearable` accept null."""

    model_config = ConfigDict(extra="forbid")
    clearable: ClassVar[set[str]] = set()

    @model_validator(mode="after")
    def _no_empty_required_fields(self):
        for name in self.model_fields_set - self.clearable:
            if getattr(self, name) is None:
                raise ValueError(f"{name} cannot be empty")
        return self

    def changes(self) -> dict:
        return self.model_dump(exclude_unset=True)


class SourceReference(BaseModel):
    document_id: UUID | None = None
    filename: str = Field(max_length=255)
    page: int | None = None
