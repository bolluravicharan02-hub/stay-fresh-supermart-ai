"""OCR processing result ORM model."""
from __future__ import annotations
from decimal import Decimal
from typing import TYPE_CHECKING, Any
from uuid import UUID
from sqlalchemy import CheckConstraint, Enum, ForeignKey, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import UUIDTimestampSoftDeleteModel
from app.models.enums import OCRStatus
if TYPE_CHECKING:
 from app.models.invoice import Invoice
class OCRResult(UUIDTimestampSoftDeleteModel):
    """Persisted OCR output and execution metadata for one invoice."""
    __tablename__="ocr_results"
    __table_args__=(CheckConstraint("confidence IS NULL OR (confidence >= 0 AND confidence <= 1)", name="ck_ocr_results_confidence_range"), CheckConstraint("processing_time IS NULL OR processing_time >= 0", name="ck_ocr_results_processing_time_nonnegative"))
    invoice_id: Mapped[UUID] = mapped_column(ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    provider: Mapped[str] = mapped_column(String(100), nullable=False); raw_text: Mapped[str | None] = mapped_column(Text); structured_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(5,4)); processing_time: Mapped[Decimal | None] = mapped_column(Numeric(12,3)); status: Mapped[OCRStatus] = mapped_column(Enum(OCRStatus, native_enum=False, create_constraint=True), nullable=False, default=OCRStatus.PENDING); error_message: Mapped[str | None] = mapped_column(Text)
    invoice: Mapped["Invoice"] = relationship(back_populates="ocr_result")
