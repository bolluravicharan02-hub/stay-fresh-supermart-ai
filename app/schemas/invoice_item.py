"""Invoice item request and response schemas."""
from __future__ import annotations
from decimal import Decimal
from uuid import UUID
from pydantic import Field, field_validator
from app.models.enums import MatchStatus
from app.schemas.common import AuditResponseSchema, SchemaBase
class InvoiceItemFields:
 invoice_id: UUID; line_number: int = Field(ge=1); ocr_product_name: str; matched_product_name: str | None = None; matched_product_code: str | None = None; barcode: str | None = None; quantity: Decimal = Field(gt=0, max_digits=14, decimal_places=3); unit: str | None = None
 purchase_price: Decimal = Field(default=Decimal("0"), ge=0, max_digits=14, decimal_places=2); selling_price: Decimal = Field(default=Decimal("0"), ge=0, max_digits=14, decimal_places=2); mrp: Decimal = Field(default=Decimal("0"), ge=0, max_digits=14, decimal_places=2); discount: Decimal = Field(default=Decimal("0"), ge=0, max_digits=14, decimal_places=2); tax: Decimal = Field(default=Decimal("0"), ge=0, max_digits=14, decimal_places=2); line_total: Decimal = Field(default=Decimal("0"), ge=0, max_digits=14, decimal_places=2); confidence_score: Decimal | None = Field(default=None, ge=0, le=1, max_digits=5, decimal_places=4); match_status: MatchStatus = MatchStatus.UNMATCHED; remarks: str | None = None
class InvoiceItemCreate(InvoiceItemFields, SchemaBase): pass
class InvoiceItemUpdate(SchemaBase):
 line_number: int | None = Field(default=None, ge=1); ocr_product_name: str | None = None; matched_product_name: str | None = None; matched_product_code: str | None = None; barcode: str | None = None; quantity: Decimal | None = Field(default=None, gt=0, max_digits=14, decimal_places=3); unit: str | None = None; purchase_price: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2); selling_price: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2); mrp: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2); discount: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2); tax: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2); line_total: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2); confidence_score: Decimal | None = Field(default=None, ge=0, le=1, max_digits=5, decimal_places=4); match_status: MatchStatus | None = None; remarks: str | None = None
class InvoiceItemResponse(AuditResponseSchema, InvoiceItemFields): pass
class InvoiceItemInternal(InvoiceItemResponse): pass
