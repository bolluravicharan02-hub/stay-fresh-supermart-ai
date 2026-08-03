"""Invoice request and response schemas."""
from __future__ import annotations
from datetime import date
from decimal import Decimal
from uuid import UUID
from pydantic import Field, field_validator, model_validator
from app.models.enums import AutomationStatus, InvoiceStatus, MatchingStatus, OCRStatus
from app.schemas.common import AuditResponseSchema, SchemaBase
class InvoiceFields:
 invoice_number: str; supplier_id: UUID; invoice_date: date; due_date: date | None = None
 subtotal: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2); discount: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2); cgst: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2); sgst: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2); igst: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2); tax: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2); grand_total: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2)
 currency: str = Field(default="INR", min_length=3, max_length=3); status: InvoiceStatus = InvoiceStatus.DRAFT; ocr_status: OCRStatus = OCRStatus.PENDING; matching_status: MatchingStatus = MatchingStatus.PENDING; automation_status: AutomationStatus = AutomationStatus.NOT_QUEUED; notes: str | None = None; source_filename: str | None = None; source_filepath: str | None = None
 @field_validator("subtotal", "discount", "cgst", "sgst", "igst", "tax", "grand_total")
 @classmethod
 def validate_money(cls, value: Decimal):
  if value < 0: raise ValueError("monetary values must be non-negative")
  return value
 @model_validator(mode="after")
 def validate_dates(self):
  if self.due_date and self.due_date < self.invoice_date: raise ValueError("due_date cannot precede invoice_date")
  return self
class InvoiceCreate(InvoiceFields, SchemaBase): pass
class InvoiceUpdate(SchemaBase):
 invoice_number: str | None = None; supplier_id: UUID | None = None; invoice_date: date | None = None; due_date: date | None = None; subtotal: Decimal | None = Field(default=None, max_digits=14, decimal_places=2); discount: Decimal | None = Field(default=None, max_digits=14, decimal_places=2); cgst: Decimal | None = Field(default=None, max_digits=14, decimal_places=2); sgst: Decimal | None = Field(default=None, max_digits=14, decimal_places=2); igst: Decimal | None = Field(default=None, max_digits=14, decimal_places=2); tax: Decimal | None = Field(default=None, max_digits=14, decimal_places=2); grand_total: Decimal | None = Field(default=None, max_digits=14, decimal_places=2); currency: str | None = Field(default=None, min_length=3, max_length=3); status: InvoiceStatus | None = None; ocr_status: OCRStatus | None = None; matching_status: MatchingStatus | None = None; automation_status: AutomationStatus | None = None; notes: str | None = None; source_filename: str | None = None; source_filepath: str | None = None
 @field_validator("subtotal", "discount", "cgst", "sgst", "igst", "tax", "grand_total")
 @classmethod
 def validate_optional_money(cls, value: Decimal | None):
  if value is not None and value < 0: raise ValueError("monetary values must be non-negative")
  return value
class InvoiceResponse(AuditResponseSchema, InvoiceFields): pass
class InvoiceInternal(InvoiceResponse): pass
