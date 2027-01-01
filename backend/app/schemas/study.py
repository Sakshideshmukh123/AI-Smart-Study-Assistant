"""Request and response shapes for the AI study tools."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, field_validator

Line = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=2000)]


class AnswerRequest(BaseModel):
    question: LongText
    marks: Literal[2, 5, 10] = 5
    subject: str = Field("", max_length=200)
    use_documents: bool = True


class Source(BaseModel):
    filename: str
    excerpt: str | None = None


class Download(BaseModel):
    filename: str
    media_type: str
    data: str = Field(description="Base64 content")


class AnswerResponse(BaseModel):
    text: str
    sources: list[Source] = Field(description="Files given to Gemini, not proof that each was used")
    downloads: list[Download]


class AgentRequest(BaseModel):
    goal: LongText


class AgentStep(BaseModel):
    tool: str
    label: str
    summary: str
    ok: bool


class AgentResponse(BaseModel):
    mode: Literal["gemini", "local"]
    text: str
    steps: list[AgentStep]
    sources: list[Source]
    downloads: list[Download]


class PlanRequest(BaseModel):
    exam_date: date
    daily_hours: int = Field(ge=1, le=10)
    subjects: list[Line] = Field(min_length=1, max_length=20)

    @field_validator("exam_date")
    @classmethod
    def _in_the_future(cls, value: date) -> date:
        if not 1 <= (value - date.today()).days <= 365:
            raise ValueError("choose a date within the next year")
        return value


class PlanResponse(BaseModel):
    text: str
    downloads: list[Download]


class BlueprintRequest(BaseModel):
    subject: Line
    total_marks: Literal[50, 70, 100] = 100
    duration: Literal["1.5 Hours", "2 Hours", "3 Hours"] = "3 Hours"
    use_ai: bool = False


class BlueprintResponse(BaseModel):
    mode: Literal["gemini", "template"]
    text: str
    topics: list[str]
    downloads: list[Download]
