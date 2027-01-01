"""The student's own settings."""

from datetime import date
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from backend.app.core import clock
from backend.app.models.learning import Preferences
from backend.app.schemas import learning as schemas


def read(session: Session, owner_id: UUID) -> schemas.Preferences:
    saved = session.get(Preferences, owner_id)
    return schemas.Preferences(timezone=saved.timezone if saved else "UTC", is_set=saved is not None)


def save(session: Session, owner_id: UUID, patch: schemas.PreferencesPatch) -> schemas.Preferences:
    session.merge(Preferences(owner_id=owner_id, timezone=patch.timezone))
    session.commit()
    return read(session, owner_id)


def zone_of(session: Session, owner_id: UUID) -> ZoneInfo:
    return ZoneInfo(read(session, owner_id).timezone)


def today(session: Session, owner_id: UUID) -> date:
    return clock.local_day(clock.now(), zone_of(session, owner_id))
