"""Supplier ORM model."""
from __future__ import annotations
from typing import TYPE_CHECKING
from sqlalchemy import Boolean, CheckConstraint, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import UUIDTimestampSoftDeleteModel
if TYPE_CHECKING:
 from app.models.invoice import Invoice
class Supplier(UUIDTimestampSoftDeleteModel):
    """Supplier master record that owns supplier invoices."""
    __tablename__ = "suppliers"
    __table_args__ = (CheckConstraint("length(trim(supplier_name)) > 0", name="ck_suppliers_name_not_blank"), Index("ix_suppliers_supplier_name", "supplier_name"))
    supplier_code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    supplier_name: Mapped[str] = mapped_column(String(255), nullable=False)
    gst_number: Mapped[str | None] = mapped_column(String(15), unique=True)
    phone: Mapped[str | None] = mapped_column(String(30)); email: Mapped[str | None] = mapped_column(String(255))
    address: Mapped[str | None] = mapped_column(Text); city: Mapped[str | None] = mapped_column(String(100)); state: Mapped[str | None] = mapped_column(String(100)); country: Mapped[str] = mapped_column(String(100), nullable=False, default="India"); postal_code: Mapped[str | None] = mapped_column(String(20))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    invoices: Mapped[list["Invoice"]] = relationship(back_populates="supplier", cascade="save-update, merge")
