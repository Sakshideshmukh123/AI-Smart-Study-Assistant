"""What routes can ask for: the user, the database, the file store and page numbers."""

from typing import Annotated

from fastapi import Depends, Query, Request
from sqlalchemy.orm import Session

from backend.app.core.database import get_session
from backend.app.core.security import CurrentUser, get_current_user, get_student
from backend.app.services.storage import FileStore

User = Annotated[CurrentUser, Depends(get_current_user)]
Student = Annotated[CurrentUser, Depends(get_student)]
Db = Annotated[Session, Depends(get_session)]


def _store(request: Request) -> FileStore:
    return request.app.state.store


Store = Annotated[FileStore, Depends(_store)]
PageNumber = Annotated[int, Query(ge=1, le=10_000)]
PageSize = Annotated[int, Query(ge=1, le=100)]
Search = Annotated[str | None, Query(max_length=200)]
