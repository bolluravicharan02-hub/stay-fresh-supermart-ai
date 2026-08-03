"""Database model, constraints, and relationship tests."""
from datetime import date
from decimal import Decimal
import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.models import Invoice, InvoiceItem, OCRResult, ProcessingLog, Supplier
from app.models.enums import MatchStatus, OCRStatus

def make_supplier() -> Supplier:
    """Create a valid supplier fixture."""
    return Supplier(supplier_code="SUP-001", supplier_name="Test Supplier", gst_number="33ABCDE1234F1Z5")

def test_invoice_relationships_and_cascade(db_session: Session) -> None:
    """Invoice owns items, OCR result, and processing logs."""
    supplier=make_supplier()
    invoice=Invoice(supplier=supplier, invoice_number="INV-001", invoice_date=date.today(), subtotal=Decimal("100"), grand_total=Decimal("100"))
    invoice.items.append(InvoiceItem(line_number=1, ocr_product_name="Rice", quantity=Decimal("1"), line_total=Decimal("100"), match_status=MatchStatus.UNMATCHED))
    invoice.ocr_result=OCRResult(provider="test", status=OCRStatus.PENDING)
    invoice.processing_logs.append(ProcessingLog(step="created", status="success"))
    db_session.add(invoice); db_session.commit(); invoice_id=invoice.id
    assert invoice.supplier.supplier_name == "Test Supplier"
    assert len(invoice.items) == 1
    assert invoice.ocr_result is not None
    db_session.delete(invoice); db_session.commit()
    assert db_session.get(InvoiceItem, invoice.items[0].id) is None
    assert db_session.get(OCRResult, invoice.ocr_result.id) is None
    assert db_session.get(ProcessingLog, invoice.processing_logs[0].id) is None
    assert db_session.get(Invoice, invoice_id) is None

def test_invoice_due_date_check_constraint(db_session: Session) -> None:
    """Database rejects a due date that precedes the invoice date."""
    supplier=make_supplier(); db_session.add(supplier); db_session.commit()
    db_session.add(Invoice(supplier_id=supplier.id, invoice_number="INV-002", invoice_date=date(2026,2,2), due_date=date(2026,2,1)))
    with pytest.raises(IntegrityError): db_session.commit()
