"""Product request and response schemas."""
from __future__ import annotations
from decimal import Decimal
from pydantic import Field, field_validator
from app.schemas.common import AuditResponseSchema, DecimalValidationMixin, SchemaBase
class ProductFields(DecimalValidationMixin):
 barcode: str | None = None; product_code: str; product_name: str; brand: str | None = None; category: str | None = None; unit: str | None = None
 mrp: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2); purchase_price: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2); selling_price: Decimal = Field(default=Decimal("0"), max_digits=14, decimal_places=2); gst_percentage: Decimal = Field(default=Decimal("0"), max_digits=5, decimal_places=2); google_sheet_row: int | None = Field(default=None, ge=1); is_active: bool = True
 @field_validator("mrp", "purchase_price", "selling_price", "gst_percentage")
 @classmethod
 def validate_nonnegative(cls, value: Decimal, info):
  if value < 0: raise ValueError(f"{info.field_name} must be non-negative")
  if info.field_name == "gst_percentage" and value > 100: raise ValueError("gst_percentage cannot exceed 100")
  return value
class ProductCreate(ProductFields, SchemaBase): pass
class ProductUpdate(SchemaBase):
 barcode: str | None = None; product_code: str | None = None; product_name: str | None = None; brand: str | None = None; category: str | None = None; unit: str | None = None; mrp: Decimal | None = Field(default=None, max_digits=14, decimal_places=2); purchase_price: Decimal | None = Field(default=None, max_digits=14, decimal_places=2); selling_price: Decimal | None = Field(default=None, max_digits=14, decimal_places=2); gst_percentage: Decimal | None = Field(default=None, max_digits=5, decimal_places=2); google_sheet_row: int | None = Field(default=None, ge=1); is_active: bool | None = None
 @field_validator("mrp", "purchase_price", "selling_price", "gst_percentage")
 @classmethod
 def validate_amounts(cls, value: Decimal | None, info):
  if value is not None and value < 0: raise ValueError(f"{info.field_name} must be non-negative")
  if info.field_name == "gst_percentage" and value is not None and value > 100: raise ValueError("gst_percentage cannot exceed 100")
  return value
class ProductResponse(AuditResponseSchema, ProductFields): pass
class ProductInternal(ProductResponse): pass
