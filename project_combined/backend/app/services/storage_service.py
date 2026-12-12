"""
Storage abstraction so the rest of the codebase never touches the
filesystem or S3 SDK directly. Swapping `STORAGE_BACKEND=s3` in config
is enough to move uploads to object storage without touching callers.
"""
import os
import shutil
import uuid
from abc import ABC, abstractmethod
from pathlib import Path

from fastapi import UploadFile

from app.core.config import settings
from app.core.exceptions import (
    FileTooLargeException,
    UnsupportedFileTypeException,
)
from app.core.logging import get_logger

logger = get_logger(__name__)


class StorageBackend(ABC):
    @abstractmethod
    async def save(self, file: UploadFile, subdir: str) -> tuple[str, str, int]:
        """Returns (file_path, public_url, size_bytes)."""

    @abstractmethod
    def delete(self, file_path: str) -> None:
        ...

    @abstractmethod
    def url_for(self, file_path: str) -> str:
        ...


class LocalStorageBackend(StorageBackend):
    def __init__(self, base_dir: str):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    async def save(self, file: UploadFile, subdir: str) -> tuple[str, str, int]:
        target_dir = self.base_dir / subdir
        target_dir.mkdir(parents=True, exist_ok=True)

        ext = Path(file.filename or "").suffix.lower()
        if ext not in settings.ALLOWED_EXTENSIONS:
            raise UnsupportedFileTypeException(
                f"File extension '{ext}' is not supported."
            )

        unique_name = f"{uuid.uuid4().hex}{ext}"
        dest_path = target_dir / unique_name

        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        size = 0
        with open(dest_path, "wb") as out_file:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > max_bytes:
                    out_file.close()
                    os.remove(dest_path)
                    raise FileTooLargeException(
                        f"File exceeds the {settings.MAX_UPLOAD_SIZE_MB}MB limit."
                    )
                out_file.write(chunk)

        rel_path = str(dest_path.relative_to(self.base_dir))
        return str(dest_path), self.url_for(rel_path), size

    def delete(self, file_path: str) -> None:
        try:
            os.remove(file_path)
        except FileNotFoundError:
            logger.warning("file_delete_missing", path=file_path)

    def url_for(self, file_path: str) -> str:
        return f"/media/{file_path}"


class S3StorageBackend(StorageBackend):
    """
    Placeholder S3 backend. Wire up boto3 here when STORAGE_BACKEND=s3;
    kept structurally identical to LocalStorageBackend so the swap is a
    single line in `get_storage_backend()`.
    """

    def __init__(self):
        self.bucket = settings.S3_BUCKET_NAME

    async def save(self, file: UploadFile, subdir: str) -> tuple[str, str, int]:
        raise NotImplementedError(
            "S3 backend not configured. Install boto3 and implement save()."
        )

    def delete(self, file_path: str) -> None:
        raise NotImplementedError

    def url_for(self, file_path: str) -> str:
        return f"https://{self.bucket}.s3.{settings.S3_REGION}.amazonaws.com/{file_path}"


def get_storage_backend() -> StorageBackend:
    if settings.STORAGE_BACKEND == "s3":
        return S3StorageBackend()
    return LocalStorageBackend(settings.UPLOAD_DIR)
