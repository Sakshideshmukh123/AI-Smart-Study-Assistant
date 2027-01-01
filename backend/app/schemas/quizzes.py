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


class QuizQuestion(BaseModel):
    topic_title: str
    question: str
    options: list[str]


class QuizResponse(BaseModel):
    """A quiz to take. It never contains the correct answers."""

    id: UUID
    mode: Literal["gemini", "notes"]
    questions: list[QuizQuestion]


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
    correct: int
    total: int
    questions: list[MarkedQuestion]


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
