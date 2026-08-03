"""Supplier request and response schemas."""
from __future__ import annotations
from app.schemas.common import AuditResponseSchema, GSTValidationMixin, SchemaBase
class SupplierCreate(GSTValidationMixin, SchemaBase):
 supplier_code: str; supplier_name: str; gst_number: str | None = None; phone: str | None = None; email: str | None = None; address: str | None = None; city: str | None = None; state: str | None = None; country: str = "India"; postal_code: str | None = None; is_active: bool = True
class SupplierUpdate(GSTValidationMixin, SchemaBase):
 supplier_code: str | None = None; supplier_name: str | None = None; gst_number: str | None = None; phone: str | None = None; email: str | None = None; address: str | None = None; city: str | None = None; state: str | None = None; country: str | None = None; postal_code: str | None = None; is_active: bool | None = None
class SupplierResponse(AuditResponseSchema):
 supplier_code: str; supplier_name: str; gst_number: str | None; phone: str | None; email: str | None; address: str | None; city: str | None; state: str | None; country: str; postal_code: str | None; is_active: bool
class SupplierInternal(SupplierResponse): pass
