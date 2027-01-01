"""Request and response shapes for placement preparation, lectures and rewards."""

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from backend.app.schemas.common import Saved

Kind = Literal["aptitude", "assessment", "gd", "project", "technical", "managerial", "hr"]
Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]


class ResumeInfo(BaseModel):
    filename: str
    words: int
    preview: str = Field(description="The beginning of the text that was read, so the student can check it")
    updated_at: datetime


class RoundRequest(BaseModel):
    kind: Kind
    track: Annotated[str, Field(max_length=60)] = "Computer and IT"
    role: Short = ""
    topic: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = Field("", description="Group discussion only. Empty picks one.")


class Turn(BaseModel):
    speaker: str
    text: str


class TestQuestion(BaseModel):
    section: str
    question: str
    options: list[str]


class RoundSummary(Saved):
    kind: Kind
    title: str
    track: str
    role: str
    status: Literal["open", "completed"]
    score: int | None
    started_at: datetime
    completed_at: datetime | None


class RoundDetail(RoundSummary):
    topic: str
    questions: list[TestQuestion] = Field(description="Without the correct answers. They are in the report after the test.")
    turns: list[Turn]
    answers_left: int = Field(description="Interviews and discussions: how many more times the student speaks")
    seconds_left: int | None
    report: dict | None


class Answers(BaseModel):
    answers: list[Annotated[int, Field(ge=0, le=3)] | None] = Field(max_length=50)


class Reply(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class AreaResult(BaseModel):
    kind: Kind
    name: str
    score: int
    rounds: int


class KindResult(BaseModel):
    kind: Kind
    title: str
    completed: int
    latest: int | None
    best: int | None
    change: int | None = Field(description="Latest score minus the one before it")


class Advice(BaseModel):
    kind: Kind
    area: str
    score: int
    advice: str
    practice: str


class Overview(BaseModel):
    kinds: list[KindResult]
    average: int | None = Field(description="Average of the latest score of each round type that was completed")
    strongest: list[AreaResult]
    weakest: list[AreaResult]
    plan: list[Advice]
    rounds: list[RoundSummary]
    tracks: list[str]
    resume: ResumeInfo | None


class Badge(BaseModel):
    key: str
    title: str
    text: str
    progress: int
    target: int
    earned: bool


class RewardDay(BaseModel):
    date: date
    active: bool


class Rewards(BaseModel):
    streak_days: int
    longest_streak: int
    active_today: bool
    points: int
    level: int
    level_points: int = Field(description="Points collected in this level")
    level_target: int
    today_points: int
    daily_goal: int
    week: list[RewardDay]
    badges: list[Badge]
