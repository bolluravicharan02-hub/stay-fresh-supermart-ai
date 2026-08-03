"""Invoice ORM model."""
from __future__ import annotations
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID
from sqlalchemy import CheckConstraint, Date, Enum, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import UUIDTimestampSoftDeleteModel
from app.models.enums import AutomationStatus, InvoiceStatus, MatchingStatus, OCRStatus
if TYPE_CHECKING:
 from app.models.supplier import Supplier
 from app.models.invoice_item import InvoiceItem
 from app.models.ocr_result import OCRResult
 from app.models.processing_log import ProcessingLog
class Invoice(UUIDTimestampSoftDeleteModel):
    """Supplier invoice and its processing lifecycle."""
    __tablename__="invoices"
    __table_args__=(CheckConstraint("subtotal >= 0 AND discount >= 0 AND cgst >= 0 AND sgst >= 0 AND igst >= 0 AND tax >= 0 AND grand_total >= 0", name="ck_invoices_amounts_nonnegative"), CheckConstraint("due_date IS NULL OR due_date >= invoice_date", name="ck_invoices_due_date"), Index("ix_invoices_invoice_number", "invoice_number"), Index("ix_invoices_invoice_date", "invoice_date"), Index("ix_invoices_status", "status"), Index("ix_invoices_supplier_number", "supplier_id", "invoice_number", unique=True))
    invoice_number: Mapped[str] = mapped_column(String(100), nullable=False)
    supplier_id: Mapped[UUID] = mapped_column(ForeignKey("suppliers.id", ondelete="RESTRICT"), nullable=False, index=True)
    invoice_date: Mapped[date] = mapped_column(Date, nullable=False); due_date: Mapped[date | None] = mapped_column(Date)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(14,2), nullable=False, default=Decimal("0")); discount: Mapped[Decimal] = mapped_column(Numeric(14,2), nullable=False, default=Decimal("0")); cgst: Mapped[Decimal] = mapped_column(Numeric(14,2), nullable=False, default=Decimal("0")); sgst: Mapped[Decimal] = mapped_column(Numeric(14,2), nullable=False, default=Decimal("0")); igst: Mapped[Decimal] = mapped_column(Numeric(14,2), nullable=False, default=Decimal("0")); tax: Mapped[Decimal] = mapped_column(Numeric(14,2), nullable=False, default=Decimal("0")); grand_total: Mapped[Decimal] = mapped_column(Numeric(14,2), nullable=False, default=Decimal("0"))
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    status: Mapped[InvoiceStatus] = mapped_column(Enum(InvoiceStatus, native_enum=False, create_constraint=True), nullable=False, default=InvoiceStatus.DRAFT)
    ocr_status: Mapped[OCRStatus] = mapped_column(Enum(OCRStatus, native_enum=False, create_constraint=True), nullable=False, default=OCRStatus.PENDING)
    matching_status: Mapped[MatchingStatus] = mapped_column(Enum(MatchingStatus, native_enum=False, create_constraint=True), nullable=False, default=MatchingStatus.PENDING)
    automation_status: Mapped[AutomationStatus] = mapped_column(Enum(AutomationStatus, native_enum=False, create_constraint=True), nullable=False, default=AutomationStatus.NOT_QUEUED)
    notes: Mapped[str | None] = mapped_column(Text); source_filename: Mapped[str | None] = mapped_column(String(255)); source_filepath: Mapped[str | None] = mapped_column(String(1024))
    supplier: Mapped["Supplier"] = relationship(back_populates="invoices")
    items: Mapped[list["InvoiceItem"]] = relationship(back_populates="invoice", cascade="all, delete-orphan", order_by="InvoiceItem.line_number")
    ocr_result: Mapped["OCRResult | None"] = relationship(back_populates="invoice", cascade="all, delete-orphan", uselist=False)
    processing_logs: Mapped[list["ProcessingLog"]] = relationship(back_populates="invoice", cascade="all, delete-orphan", order_by="ProcessingLog.created_at")
