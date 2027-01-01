"""Request and response shapes for notes, bookmarks, recommendations, the dashboard, analytics and the AI workspace."""

from datetime import date, datetime
from typing import Annotated, ClassVar, Literal
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints, field_validator, model_validator

from backend.app.schemas.common import Patch, Priority, Saved, ShortText, SourceReference, Tag, Title, unique_tags
from backend.app.schemas.documents import DocumentSummary
from backend.app.schemas.learning import Accuracy, GoalResponse, SubjectSummary, TaskResponse
from backend.app.schemas.quizzes import AttemptSummary

Content = Annotated[str, Field(max_length=100_000)]


# --- Notes ---

class NoteRequest(BaseModel):
    title: Title
    content: Content = ""
    subject_id: UUID | None = None
    source_document_id: UUID | None = None
    origin: Literal["manual", "ai"] = "manual"
    tags: list[Tag] = Field([], max_length=20)
    sources: list[SourceReference] = Field([], max_length=50)

    _tags = field_validator("tags")(unique_tags)


class NotePatch(Patch):
    clearable: ClassVar[set[str]] = {"subject_id"}

    title: Title | None = None
    content: Content | None = None
    subject_id: UUID | None = None
    tags: list[Tag] | None = Field(None, max_length=20)
    is_pinned: bool | None = None
    is_favorite: bool | None = None

    _tags = field_validator("tags")(lambda value: unique_tags(value) if value else value)


class NoteResponse(Saved):
    title: str
    content: str
    subject_id: UUID | None
    source_document_id: UUID | None
    origin: Literal["manual", "ai"]
    tags: list[str]
    sources: list[SourceReference]
    is_pinned: bool
    is_favorite: bool
    created_at: datetime
    updated_at: datetime


# --- Bookmarks ---

BookmarkType = Literal["question", "explanation", "note", "document", "mistake", "concept"]


class BookmarkRequest(BaseModel):
    resource_type: BookmarkType
    resource_id: UUID | None = Field(None, description="The document, the note, or the assessment that holds the question")
    position: int | None = Field(None, ge=0, le=100, description="The question's place in its assessment, from 0")
    title: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""
    content: Annotated[str, StringConstraints(strip_whitespace=True, max_length=10_000)] = ""
    annotation: ShortText = ""
    subject_id: UUID | None = None

    @model_validator(mode="after")
    def _points_to_something(self):
        if self.resource_type in ("note", "document", "mistake") and self.resource_id is None:
            raise ValueError("resource_id is required for this type")
        if self.resource_id is None and not (self.title and self.content):
            raise ValueError("title and content are required when there is no resource_id")
        if self.resource_type in ("question", "mistake") and self.resource_id and self.position is None:
            raise ValueError("position is required for a question in an assessment")
        return self


class BookmarkPatch(Patch):
    clearable: ClassVar[set[str]] = {"subject_id"}

    annotation: ShortText | None = None
    subject_id: UUID | None = None


class BookmarkResponse(Saved):
    resource_type: BookmarkType
    resource_id: UUID | None
    attempt_id: UUID | None = Field(None, description="The latest results page that shows this question")
    title: str
    content: str
    annotation: str
    subject_id: UUID | None
    created_at: datetime


# --- Recommendations ---

class RecommendationResponse(Saved):
    subject_id: UUID | None
    source: str = Field(description="rules, or the name of the agent that made it")
    recommendation_type: str
    title: str
    reason: str
    evidence: str
    action_label: str
    action_url: str
    priority: Priority
    status: Literal["active", "accepted", "dismissed", "completed", "expired"]
    created_at: datetime


class RecommendationPatch(BaseModel):
    status: Literal["accepted", "dismissed", "completed"]


# --- Activity, dashboard and analytics ---

ActivityType = Literal[
    "document_uploaded", "document_processed", "notes_generated", "note_saved", "assessment_completed", "session_completed",
    "goal_created", "goal_completed", "task_completed", "recommendation_accepted", "topic_completed", "video_watched", "placement_completed",
]


class ActivityResponse(BaseModel):
    id: UUID
    activity_type: ActivityType
    resource_type: str
    resource_id: UUID
    title: str | None = Field(description="Empty when the item was deleted")
    created_at: datetime


class Day(BaseModel):
    date: date
    minutes: int
    assessments: int


class DashboardStats(BaseModel):
    study_minutes: int
    documents: int
    assessments_completed: int
    average_score: int | None = Field(description="Mean score of first attempts. Empty before the first one.")
    goals_completed: int
    streak_days: int
    notes: int
    upcoming_tasks: int


class Profile(BaseModel):
    full_name: str
    email: str
    role: str
    institution: str
    course: str
    study_year: str


class OnboardingStep(BaseModel):
    key: Literal["document", "subject", "goal", "assessment", "session"]
    done: bool


class Dashboard(BaseModel):
    profile: Profile
    today: date
    timezone: str
    stats: DashboardStats
    goals: list[GoalResponse]
    tasks: list[TaskResponse]
    documents: list[DocumentSummary]
    attempts: list[AttemptSummary]
    week: list[Day]
    subjects: list[SubjectSummary]
    activities: list[ActivityResponse]
    recommendation: RecommendationResponse | None
    onboarding: list[OnboardingStep]


class ScorePoint(BaseModel):
    attempt_id: UUID
    title: str
    percent: int
    is_retry: bool
    submitted_at: datetime


class TopicAccuracy(Accuracy):
    title: str
    subject_id: UUID | None


class SubjectAccuracy(Accuracy):
    id: UUID
    name: str


class Period(BaseModel):
    start: date
    minutes: int


class Improvement(BaseModel):
    """The average of the latest three first attempts against the three before them."""

    recent: int
    previous: int


class Analytics(BaseModel):
    today: date
    days: list[Day] = Field(description="Only days with activity, in the last 26 weeks")
    weeks: list[Period]
    months: list[Period]
    scores: list[ScorePoint]
    subjects: list[SubjectAccuracy]
    topics: list[TopicAccuracy]
    goals: dict[str, int]
    active_days: int = Field(description="Days with study in the last 28 days")
    streak_days: int
    improvement: Improvement | None
    attempts_needed: int = Field(description="First attempts still needed before improvement can be measured")


# --- AI workspace ---

class StudyRequest(BaseModel):
    action: Literal["ask", "concise_notes", "detailed_notes", "descriptive_questions", "exam_questions", "summary", "explanation"]
    request: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] = Field("", description="The question or the topic")
    document_id: UUID | None = None
    subject_id: UUID | None = None
    count: int = Field(5, ge=1, le=15)
    use_documents: bool = Field(True, description="Off answers from general knowledge. This also happens when there are no documents.")

    @model_validator(mode="after")
    def _needs_text(self):
        if self.action in ("ask", "explanation") and len(self.request) < 3:
            raise ValueError("write a question or a topic")
        return self


class StudySource(SourceReference):
    number: int
    excerpt: str


class StudyResponse(BaseModel):
    mode: Literal["gemini", "search", "analysis"] = Field(description="search and analysis use no AI")
    support: Literal["supported", "partly", "not_supported", "general"] = Field(description="general: not from the student's documents")
    text: str
    sources: list[StudySource]
    subject_id: UUID | None
    document_id: UUID | None
