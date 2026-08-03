"""Stream-safe invoice upload validation and managed-storage orchestration."""
from __future__ import annotations
import hashlib
from dataclasses import dataclass
from pathlib import Path
from fastapi import UploadFile
from app.core.config import Settings
from app.integrations.exceptions import StorageError
from app.integrations.storage.service import StorageService
@dataclass(frozen=True, slots=True)
class UploadMetadata:
    """Validated stored-document metadata for database persistence."""
    original_filename: str; stored_path: Path; size_bytes: int; sha256: str; content_type: str
class UploadService:
    """Streams uploads to disk after signature, type, and size defenses."""
    _magic={b"%PDF-":"application/pdf",b"\x89PNG\r\n\x1a\n":"image/png",b"RIFF":"image/webp",b"\xff\xd8\xff":"image/jpeg"}
    _mime_extensions={"application/pdf":{".pdf"},"image/png":{".png"},"image/jpeg":{".jpg",".jpeg"},"image/webp":{".webp"}}
    def __init__(self, settings: Settings, storage: StorageService) -> None: self._settings=settings; self._storage=storage
    def _detect(self, initial: bytes) -> str:
        if initial.startswith(b"RIFF") and initial[8:12] == b"WEBP": return "image/webp"
        for magic,mime in self._magic.items():
            if initial.startswith(magic): return mime
        raise StorageError("File content does not match a supported invoice format.")
    async def save(self, upload: UploadFile) -> UploadMetadata:
        """Validate and stream an uploaded invoice to controlled temporary storage."""
        filename=Path(upload.filename or "").name
        extension=Path(filename).suffix.lower()
        if extension not in self._settings.allowed_extensions: raise StorageError("Unsupported file extension.")
        self._storage.initialize(); temporary=self._settings.temp_directory / f"upload-{__import__('uuid').uuid4().hex}.part"; digest=hashlib.sha256(); total=0; initial=b""
        try:
            with temporary.open("wb") as handle:
                while chunk:=await upload.read(1024*1024):
                    total += len(chunk)
                    if total > self._settings.max_upload_size: raise StorageError("Invoice exceeds the maximum upload size.")
                    if len(initial)<32: initial=(initial+chunk)[:32]
                    digest.update(chunk); handle.write(chunk)
            mime=self._detect(initial)
            if extension not in self._mime_extensions[mime]: raise StorageError("File extension and detected MIME type do not match.")
            if upload.content_type and upload.content_type.lower() != mime: raise StorageError("Declared MIME type and file content do not match.")
            stored=self._storage.save(temporary, filename, content_type=mime)
            return UploadMetadata(filename,stored,total,digest.hexdigest(),mime)
        finally:
            await upload.close()
            if temporary.exists(): temporary.unlink()
