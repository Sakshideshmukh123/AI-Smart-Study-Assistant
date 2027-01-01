"""Queries shared by everything a user owns. Every function needs the owner, so one user can never reach another's items."""

import json
from uuid import UUID

from sqlalchemy import Select, String, cast, func, select
from sqlalchemy.orm import Session

from backend.app.core.errors import ApiError
from backend.app.models.learning import Subject



def get[M](session: Session, model: type[M], owner_id: UUID, item_id: UUID, label: str = "Item") -> M:
    """Missing and someone else's give the same answer, so ids reveal nothing."""
    item = session.scalar(select(model).where(model.id == item_id, model.owner_id == owner_id))
    if item is None:
        raise ApiError(404, "not_found", f"{label} not found.")
    return item


def check_subject(session: Session, owner_id: UUID, subject_id: UUID | None) -> None:
    if subject_id is not None:
        get(session, Subject, owner_id, subject_id, "Subject")


def page(session: Session, query: Select, number: int, size: int) -> dict:
    total = session.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    items = session.scalars(query.limit(size).offset((number - 1) * size)).all()
    return {"items": items, "total": total, "page": number, "page_size": size}


def has_text(text: str, *columns):
    """A condition that finds the text in any of the columns. % and _ are ordinary characters here."""
    first, *rest = [column.icontains(text, autoescape=True) for column in columns]
    for condition in rest:
        first = first | condition
    return first


def has_tag(column, tag: str):
    return cast(column, String).contains(json.dumps(tag), autoescape=True)
