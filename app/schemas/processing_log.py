"""Processing log request and response schemas."""
from __future__ import annotations
from decimal import Decimal
from uuid import UUID
from pydantic import Field
from app.schemas.common import AuditResponseSchema, SchemaBase
class ProcessingLogFields:
 invoice_id: UUID; step: str; status: str; message: str | None = None; execution_time: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=3)
class ProcessingLogCreate(ProcessingLogFields, SchemaBase): pass
class ProcessingLogUpdate(SchemaBase): step: str | None = None; status: str | None = None; message: str | None = None; execution_time: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=3)
class ProcessingLogResponse(AuditResponseSchema, ProcessingLogFields): pass
class ProcessingLogInternal(ProcessingLogResponse): pass
