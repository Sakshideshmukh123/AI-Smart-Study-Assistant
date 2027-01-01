"""Request and response shapes for documents and question analysis."""

from datetime import datetime, timezone
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DocumentCategory(StrEnum):
    SYLLABUS = "syllabus"
    PYQ = "pyq"
    NOTES = "notes"


class DocumentSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    category: DocumentCategory
    filename: str
    pages: int
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def _as_utc(cls, value: datetime) -> datetime:
        # SQLite does not store the time zone. The app always saves UTC.
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


class DocumentDetail(DocumentSummary):
    text: str


class PaperReference(BaseModel):
    id: UUID
    filename: str


class Wording(BaseModel):
    question: str
    paper: PaperReference


class RepeatedQuestion(BaseModel):
    question: str
    paper_count: int
    papers: list[PaperReference]
    wordings: list[Wording] = Field(description="The original text in each paper, so a match can be checked")


class QuestionAnalysis(BaseModel):
    total_papers: int
    questions: list[RepeatedQuestion]


class NoteEvidence(BaseModel):
    document: PaperReference
    page: int
    heading: str
    excerpt: str


class QuestionEvidence(BaseModel):
    document: PaperReference
    page: int | None
    question: str


class QuizLevel(BaseModel):
    correct: int
    answered: int
    level: Literal["not_tested", "too_few", "weak", "developing", "strong"]


class TopicEvidence(BaseModel):
    key: str
    title: str
    unit: str
    paper_count: int
    priority: Literal["study_first", "find_notes", "review", "not_asked"]
    questions: list[QuestionEvidence]
    notes_status: Literal["covered", "mentioned", "missing"]
    notes: list[NoteEvidence]
    quiz: QuizLevel
    can_quiz: bool = Field(description="The notes have sentences about this topic")


class EvidenceMap(BaseModel):
    total_syllabi: int
    total_papers: int
    total_notes: int
    topics: list[TopicEvidence]
    unmatched_questions: list[QuestionEvidence] = Field(description="Questions that could not be linked to a syllabus topic")
