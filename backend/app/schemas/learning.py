"""Request and response shapes for subjects, topics, goals, tasks, study sessions and preferences."""

from datetime import date, datetime
from typing import Annotated, ClassVar, Literal
from uuid import UUID
from zoneinfo import available_timezones

from pydantic import AwareDatetime, BaseModel, Field, field_validator

from backend.app.schemas.common import Patch, Priority, Saved, ShortText, Title


class Preferences(BaseModel):
    timezone: str
    is_set: bool = Field(description="False until the student or the browser has chosen a time zone")


class PreferencesPatch(BaseModel):
    timezone: str

    @field_validator("timezone")
    @classmethod
    def _known(cls, value: str) -> str:
        if value not in available_timezones():
            raise ValueError("choose a time zone such as Asia/Kolkata")
        return value


# --- Subjects and topics ---

class Accuracy(BaseModel):
    """Measured from first attempts. `percent` is empty when there are too few answers to judge."""

    correct: int
    answered: int
    percent: int | None
    level: Literal["not_tested", "too_few", "weak", "developing", "strong"]


class TopicRequest(BaseModel):
    title: Title
    description: ShortText = ""


class SubjectRequest(BaseModel):
    name: Annotated[Title, Field(max_length=120)]
    description: ShortText = ""
    priority: Priority = "medium"
    target_date: date | None = None
    topics: list[TopicRequest] = Field([], max_length=80, description="Topics to add at once, for example from the engineering subject list")


class SubjectPatch(Patch):
    clearable: ClassVar[set[str]] = {"target_date"}

    name: Annotated[Title, Field(max_length=120)] | None = None
    description: ShortText | None = None
    priority: Priority | None = None
    target_date: date | None = None
    status: Literal["active", "archived"] | None = None


class SubjectSummary(Saved):
    name: str
    description: str
    priority: Priority
    target_date: date | None
    status: Literal["active", "archived"]
    created_at: datetime
    total_topics: int
    completed_topics: int
    documents: int
    notes: int
    assessments: int = Field(description="Submitted attempts, retries included")
    accuracy: Accuracy


class TopicPatch(Patch):
    title: Title | None = None
    description: ShortText | None = None
    is_completed: bool | None = None


class TopicImport(BaseModel):
    document_id: UUID


class TopicResponse(Saved):
    title: str
    description: str
    evidence_key: str | None
    completed_at: datetime | None
    accuracy: Accuracy


class SubjectDetail(SubjectSummary):
    topics: list[TopicResponse]


# --- Goals ---

GoalType = Literal["daily", "weekly", "subject_completion", "exam_preparation", "skill"]
Metric = Literal["manual", "study_minutes", "assessments_completed", "tasks_completed", "topics_completed"]
GoalStatus = Literal["not_started", "in_progress", "completed", "overdue"]
Target = Annotated[int, Field(ge=1, le=100_000)]


class GoalRequest(BaseModel):
    title: Title
    description: ShortText = ""
    subject_id: UUID | None = None
    goal_type: GoalType
    metric: Metric = Field("manual", description="What counts as progress. Anything except manual is counted from saved records.")
    target_value: Target
    priority: Priority = "medium"
    start_date: date | None = Field(None, description="Today when empty")
    deadline: date | None = Field(None, description="Filled in for daily and weekly goals")


class GoalPatch(Patch):
    clearable: ClassVar[set[str]] = {"subject_id", "deadline"}

    title: Title | None = None
    description: ShortText | None = None
    subject_id: UUID | None = None
    target_value: Target | None = None
    current_value: Annotated[int, Field(ge=0, le=100_000)] | None = None
    priority: Priority | None = None
    start_date: date | None = None
    deadline: date | None = None


class GoalResponse(Saved):
    title: str
    description: str
    subject_id: UUID | None
    goal_type: GoalType
    metric: Metric
    target_value: int
    current_value: int
    priority: Priority
    start_date: date
    deadline: date | None
    status: GoalStatus
    completed_at: datetime | None


# --- Study tasks ---

Minutes = Annotated[int, Field(ge=5, le=720)]


class TaskRequest(BaseModel):
    title: Title
    description: ShortText = ""
    subject_id: UUID | None = None
    scheduled_at: AwareDatetime
    deadline: AwareDatetime | None = None
    estimated_minutes: Minutes = 30
    priority: Priority = "medium"


class TaskPatch(Patch):
    clearable: ClassVar[set[str]] = {"subject_id", "deadline"}

    title: Title | None = None
    description: ShortText | None = None
    subject_id: UUID | None = None
    scheduled_at: AwareDatetime | None = None
    deadline: AwareDatetime | None = None
    estimated_minutes: Minutes | None = None
    priority: Priority | None = None
    is_completed: bool | None = None


class TaskResponse(Saved):
    title: str
    description: str
    subject_id: UUID | None
    scheduled_at: datetime
    deadline: datetime | None
    estimated_minutes: int
    priority: Priority
    source: str
    completed_at: datetime | None


# --- Study sessions ---

class SessionRequest(BaseModel):
    planned_minutes: int = Field(25, ge=1, le=240)
    subject_id: UUID | None = None


class SessionPatch(BaseModel):
    action: Literal["pause", "resume", "complete", "discard"]


class SessionResponse(Saved):
    subject_id: UUID | None
    planned_minutes: int
    status: Literal["running", "paused", "completed"]
    active_seconds: int = Field(description="Time studied so far, without pauses")
    started_at: datetime
    ended_at: datetime | None

