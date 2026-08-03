"""Product master ORM model."""
from __future__ import annotations
from decimal import Decimal
from sqlalchemy import Boolean, CheckConstraint, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import UUIDTimestampSoftDeleteModel
class Product(UUIDTimestampSoftDeleteModel):
    """Product master synchronized from the approved product source."""
    __tablename__="products"
    __table_args__=(CheckConstraint("mrp >= 0", name="ck_products_mrp_nonnegative"), CheckConstraint("purchase_price >= 0", name="ck_products_purchase_price_nonnegative"), CheckConstraint("selling_price >= 0", name="ck_products_selling_price_nonnegative"), CheckConstraint("gst_percentage >= 0 AND gst_percentage <= 100", name="ck_products_gst_percentage_range"), Index("ix_products_barcode", "barcode"), Index("ix_products_product_code", "product_code"))
    barcode: Mapped[str | None] = mapped_column(String(100), unique=True)
    product_code: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    product_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    brand: Mapped[str | None] = mapped_column(String(150)); category: Mapped[str | None] = mapped_column(String(150)); unit: Mapped[str | None] = mapped_column(String(50))
    mrp: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal("0"))
    purchase_price: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal("0"))
    selling_price: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal("0"))
    gst_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=Decimal("0"))
    google_sheet_row: Mapped[int | None] = mapped_column(nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
