"""Keeps original files on disk under names made by the server. The user's file name is never used as a path."""

from pathlib import Path
from uuid import UUID, uuid4


class FileStore:
    def __init__(self, root: Path):
        self.root = root.resolve()

    def save(self, owner_id: UUID, file_type: str, content: bytes) -> str:
        key = f"{owner_id.hex}/{uuid4().hex}.{file_type}"
        path = self.path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return key

    def path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError("The storage key points outside the upload folder.")
        return path

    def read(self, key: str) -> bytes:
        return self.path(key).read_bytes()

    def delete(self, key: str | None) -> None:
        if key:
            self.path(key).unlink(missing_ok=True)
