"""Request and response shapes for practice quizzes."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from backend.app.schemas.documents import QuizLevel


class QuizRequest(BaseModel):
    topic: str | None = Field(None, max_length=200, description="A topic key from the evidence map. Empty picks topics for you.")
    count: int = Field(5, ge=1, le=15)
    use_ai: bool = False
    subject_id: UUID | None = Field(None, description="Use only this subject's documents")
    document_id: UUID | None = Field(None, description="Use only this document as notes")


class QuizQuestion(BaseModel):
    topic_title: str
    question: str
    options: list[str]


class QuizResponse(BaseModel):
    """A quiz to take. It never contains the correct answers."""

    id: UUID
    title: str
    mode: Literal["gemini", "notes"]
    questions: list[QuizQuestion]


class AttemptResponse(QuizResponse):
    """An open attempt. It never contains the correct answers."""

    attempt_id: UUID
    started_at: datetime


class QuizAnswers(BaseModel):
    answers: list[Annotated[int, Field(ge=0, le=3)] | None] = Field(max_length=15, description="One option index per question, or null")


class MarkedQuestion(QuizQuestion):
    chosen: int | None
    answer: int
    correct: bool
    explanation: str
    filename: str | None = Field(description="Empty when the document was deleted")
    page: int


class QuizResult(BaseModel):
    id: UUID
    attempt_id: UUID
    title: str
    correct: int
    incorrect: int
    unanswered: int
    total: int
    percent: int
    is_retry: bool
    duration_seconds: int | None = Field(description="Empty for quizzes taken before the time was recorded")
    submitted_at: datetime
    questions: list[MarkedQuestion]


class AssessmentSummary(BaseModel):
    id: UUID
    title: str
    mode: Literal["gemini", "notes"]
    subject_id: UUID | None
    total_questions: int
    created_at: datetime
    attempts: int
    best_percent: int | None
    last_attempt_id: UUID | None
    in_progress: bool


class AttemptSummary(BaseModel):
    id: UUID
    quiz_id: UUID
    title: str
    subject_id: UUID | None
    status: Literal["in_progress", "submitted"]
    is_retry: bool
    total: int
    correct: int | None
    incorrect: int | None
    unanswered: int | None
    percent: int | None
    duration_seconds: int | None
    started_at: datetime
    submitted_at: datetime | None


class QuizScore(BaseModel):
    id: UUID
    submitted_at: datetime
    correct: int
    total: int


class TopicProgress(QuizLevel):
    title: str


class Progress(BaseModel):
    quizzes: list[QuizScore]
    topics: list[TopicProgress]
