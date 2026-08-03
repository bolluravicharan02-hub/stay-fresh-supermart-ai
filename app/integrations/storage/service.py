"""Secure local file storage for future supplier invoice uploads."""
from __future__ import annotations
import hashlib
import mimetypes
import os
import shutil
import time
from pathlib import Path
from uuid import uuid4
from loguru import logger
from app.core.config import Settings
from app.integrations.base.contracts import IntegrationHealth
from app.integrations.exceptions import StorageError
class StorageService:
    """Stores validated files beneath controlled upload and temporary directories."""
    def __init__(self, settings: Settings) -> None: self._settings=settings
    def initialize(self) -> None:
        """Create directories with owner-only permissions where the OS permits it."""
        for directory in (self._settings.upload_directory, self._settings.temp_directory):
            directory.mkdir(parents=True, exist_ok=True)
            if os.name != "nt": directory.chmod(0o700)
        logger.info("Local storage initialized upload_directory={} temp_directory={}", self._settings.upload_directory, self._settings.temp_directory)
    def _validated_extension(self, filename: str) -> str:
        extension=Path(filename).suffix.lower()
        if not extension or extension not in self._settings.allowed_extensions: raise StorageError("File extension is not allowed.")
        return extension
    def _validate_mime(self, filename: str, content_type: str | None) -> None:
        guessed,_=mimetypes.guess_type(filename)
        allowed={"application/pdf", "image/png", "image/jpeg", "image/webp"}
        candidate=content_type or guessed
        if candidate and candidate.lower() not in allowed: raise StorageError("File MIME type is not allowed.")
    def save(self, source: bytes | Path, filename: str, *, content_type: str | None = None, temporary: bool = False) -> Path:
        """Save bytes or a local file under a generated name after size and MIME validation."""
        self.initialize(); extension=self._validated_extension(filename); self._validate_mime(filename, content_type)
        payload=source.read_bytes() if isinstance(source, Path) else source
        if len(payload) > self._settings.max_upload_size: raise StorageError("File exceeds MAX_UPLOAD_SIZE.")
        directory=self._settings.temp_directory if temporary else self._settings.upload_directory
        destination=directory / f"{uuid4().hex}{extension}"
        try:
            destination.write_bytes(payload)
            if os.name != "nt": destination.chmod(0o600)
            logger.info("File stored filename={} bytes={} temporary={}", destination.name, len(payload), temporary)
            return destination
        except OSError as error: raise StorageError("Unable to save file to local storage.") from error
    def checksum(self, path: Path) -> str:
        """Return a SHA-256 checksum for an existing managed file."""
        if not self.exists(path): raise StorageError("Cannot calculate checksum for a missing file.")
        digest=hashlib.sha256()
        with path.open("rb") as handle:
            for block in iter(lambda: handle.read(1024*1024), b""): digest.update(block)
        return digest.hexdigest()
    def exists(self, path: Path) -> bool: return path.is_file()
    def delete(self, path: Path) -> bool:
        """Delete a managed file; refuse paths outside configured roots."""
        resolved=path.resolve(); roots=[self._settings.upload_directory.resolve(), self._settings.temp_directory.resolve()]
        if not any(root == resolved or root in resolved.parents for root in roots): raise StorageError("Refusing to delete a path outside managed storage.")
        if not resolved.exists(): return False
        try: resolved.unlink(); return True
        except OSError as error: raise StorageError("Unable to delete local storage file.") from error
    def cleanup(self, *, older_than_seconds: int = 86400, temporary_only: bool = True) -> int:
        """Remove aged files from temporary storage, or all managed storage when requested."""
        if older_than_seconds < 0: raise StorageError("older_than_seconds must be non-negative.")
        self.initialize(); directories=[self._settings.temp_directory] if temporary_only else [self._settings.temp_directory,self._settings.upload_directory]; cutoff=time.time()-older_than_seconds; removed=0
        for directory in directories:
            for item in directory.iterdir():
                if item.is_file() and item.stat().st_mtime < cutoff: item.unlink(); removed+=1
        return removed
    def health_check(self) -> IntegrationHealth:
        """Verify controlled directories can be initialized and written by the process."""
        started=time.perf_counter()
        try:
            self.initialize()
            return IntegrationHealth("local_storage", "healthy", round((time.perf_counter()-started)*1000,2), details={"upload_directory":str(self._settings.upload_directory),"temp_directory":str(self._settings.temp_directory)})
        except Exception as error:
            logger.warning("Storage health check failed error_type={}", type(error).__name__)
            return IntegrationHealth("local_storage", "unhealthy", round((time.perf_counter()-started)*1000,2), "Storage initialization failed.")
    def close(self) -> None: return None
