"""Invoice line-item ORM model."""
from __future__ import annotations
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID
from sqlalchemy import CheckConstraint, Enum, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import UUIDTimestampSoftDeleteModel
from app.models.enums import MatchStatus
if TYPE_CHECKING:
 from app.models.invoice import Invoice
class InvoiceItem(UUIDTimestampSoftDeleteModel):
    """Extracted and reviewable invoice product line."""
    __tablename__="invoice_items"
    __table_args__=(UniqueConstraint("invoice_id", "line_number", name="uq_invoice_items_invoice_line"), CheckConstraint("line_number > 0", name="ck_invoice_items_line_number_positive"), CheckConstraint("quantity > 0", name="ck_invoice_items_quantity_positive"), CheckConstraint("purchase_price >= 0 AND selling_price >= 0 AND mrp >= 0 AND discount >= 0 AND tax >= 0 AND line_total >= 0", name="ck_invoice_items_amounts_nonnegative"), CheckConstraint("confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1)", name="ck_invoice_items_confidence_range"))
    invoice_id: Mapped[UUID] = mapped_column(ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False, index=True)
    line_number: Mapped[int] = mapped_column(nullable=False); ocr_product_name: Mapped[str] = mapped_column(String(500), nullable=False)
    matched_product_name: Mapped[str | None] = mapped_column(String(500)); matched_product_code: Mapped[str | None] = mapped_column(String(100)); barcode: Mapped[str | None] = mapped_column(String(100))
    quantity: Mapped[Decimal] = mapped_column(Numeric(14,3), nullable=False); unit: Mapped[str | None] = mapped_column(String(50))
    purchase_price: Mapped[Decimal] = mapped_column(Numeric(14,2), nullable=False, default=Decimal("0")); selling_price: Mapped[Decimal] = mapped_column(Numeric(14,2), nullable=False, default=Decimal("0")); mrp: Mapped[Decimal] = mapped_column(Numeric(14,2), nullable=False, default=Decimal("0")); discount: Mapped[Decimal] = mapped_column(Numeric(14,2), nullable=False, default=Decimal("0")); tax: Mapped[Decimal] = mapped_column(Numeric(14,2), nullable=False, default=Decimal("0")); line_total: Mapped[Decimal] = mapped_column(Numeric(14,2), nullable=False, default=Decimal("0"))
    confidence_score: Mapped[Decimal | None] = mapped_column(Numeric(5,4)); match_status: Mapped[MatchStatus] = mapped_column(Enum(MatchStatus, native_enum=False, create_constraint=True), nullable=False, default=MatchStatus.UNMATCHED); remarks: Mapped[str | None] = mapped_column(Text)
    invoice: Mapped["Invoice"] = relationship(back_populates="items")
