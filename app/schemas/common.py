"""Shared Pydantic schema helpers."""
from __future__ import annotations
import re
from datetime import datetime
from decimal import Decimal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, field_validator
GST_PATTERN = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")
class SchemaBase(BaseModel): model_config = ConfigDict(from_attributes=True, extra="forbid", str_strip_whitespace=True)
class AuditResponseSchema(SchemaBase): id: UUID; created_at: datetime; updated_at: datetime; deleted_at: datetime | None = None
class GSTValidationMixin:
    @field_validator("gst_number")
    @classmethod
    def validate_gst(cls, value: str | None) -> str | None:
        if value is None or value == "": return None
        normalized=value.upper()
        if not GST_PATTERN.fullmatch(normalized): raise ValueError("GST number must be a valid 15-character Indian GSTIN")
        return normalized
class DecimalValidationMixin:
    @staticmethod
    def nonnegative(value: Decimal | None, field_name: str) -> Decimal | None:
        if value is not None and value < 0: raise ValueError(f"{field_name} must be non-negative")
        return value
