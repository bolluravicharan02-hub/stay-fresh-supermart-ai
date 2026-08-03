"""OCR result request and response schemas."""
from __future__ import annotations
from decimal import Decimal
from typing import Any
from uuid import UUID
from pydantic import Field
from app.models.enums import OCRStatus
from app.schemas.common import AuditResponseSchema, SchemaBase
class OCRResultFields:
 invoice_id: UUID; provider: str; raw_text: str | None = None; structured_json: dict[str, Any] | None = None; confidence: Decimal | None = Field(default=None, ge=0, le=1, max_digits=5, decimal_places=4); processing_time: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=3); status: OCRStatus = OCRStatus.PENDING; error_message: str | None = None
class OCRResultCreate(OCRResultFields, SchemaBase): pass
class OCRResultUpdate(SchemaBase):
 provider: str | None = None; raw_text: str | None = None; structured_json: dict[str, Any] | None = None; confidence: Decimal | None = Field(default=None, ge=0, le=1, max_digits=5, decimal_places=4); processing_time: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=3); status: OCRStatus | None = None; error_message: str | None = None
class OCRResultResponse(AuditResponseSchema, OCRResultFields): pass
class OCRResultInternal(OCRResultResponse): pass
