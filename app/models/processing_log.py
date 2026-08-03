"""Invoice processing audit-log ORM model."""
from __future__ import annotations
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID
from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import UUIDTimestampSoftDeleteModel
if TYPE_CHECKING:
 from app.models.invoice import Invoice
class ProcessingLog(UUIDTimestampSoftDeleteModel):
    """Append-oriented record of an invoice pipeline step."""
    __tablename__="processing_logs"
    __table_args__=(CheckConstraint("execution_time IS NULL OR execution_time >= 0", name="ck_processing_logs_execution_time_nonnegative"),)
    invoice_id: Mapped[UUID] = mapped_column(ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False, index=True)
    step: Mapped[str] = mapped_column(String(100), nullable=False); status: Mapped[str] = mapped_column(String(50), nullable=False); message: Mapped[str | None] = mapped_column(Text); execution_time: Mapped[Decimal | None] = mapped_column(Numeric(12,3))
    invoice: Mapped["Invoice"] = relationship(back_populates="processing_logs")
