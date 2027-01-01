"""Request and response shapes for documents and question analysis."""

from datetime import datetime
from enum import StrEnum
from typing import Annotated, ClassVar, Literal
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints, field_validator

from backend.app.schemas.common import Patch, Saved, Tag, unique_tags


class DocumentCategory(StrEnum):
    SYLLABUS = "syllabus"
    PYQ = "pyq"
    NOTES = "notes"


class DocumentStatus(StrEnum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class DocumentSummary(Saved):
    category: DocumentCategory
    filename: str
    file_type: str
    file_size: int | None = Field(description="Empty for files saved before originals were kept")
    status: DocumentStatus
    processing_error: str | None
    pages: int
    subject_id: UUID | None
    folder: str
    tags: list[str]
    is_favorite: bool
    has_original: bool
    created_at: datetime
    last_opened_at: datetime | None


class DocumentDetail(DocumentSummary):
    text: str


class DocumentPatch(Patch):
    clearable: ClassVar[set[str]] = {"subject_id"}

    filename: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=250)] | None = None
    category: DocumentCategory | None = None
    subject_id: UUID | None = None
    folder: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] | None = None
    tags: list[Tag] | None = Field(None, max_length=20)
    is_favorite: bool | None = None

    _tags = field_validator("tags")(lambda value: unique_tags(value) if value else value)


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
