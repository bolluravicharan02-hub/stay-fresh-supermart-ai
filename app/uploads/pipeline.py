"""Background invoice OCR pipeline coordinating upload, Document AI, parsing, and persistence."""
from __future__ import annotations
import time
from datetime import date
from decimal import Decimal
from uuid import UUID, uuid4
from sqlalchemy import select
from app.db.session import SessionLocal
from app.integrations.factory import IntegrationFactory, integration_factory
from app.models import Invoice, InvoiceItem, OCRResult, ProcessingLog, Supplier
from app.models.enums import InvoiceStatus, OCRStatus
from app.parsers.invoice_parser import OCRParser
class InvoiceOCRPipeline:
    """Runs one persisted invoice through OCR while preserving source OCR output."""
    def __init__(self, factory: IntegrationFactory = integration_factory, parser: OCRParser | None = None) -> None: self._factory=factory; self._parser=parser or OCRParser()
    @staticmethod
    def _log(session, invoice_id: UUID, step: str, status: str, message: str | None=None, execution_time: Decimal | None=None) -> None:
        session.add(ProcessingLog(invoice_id=invoice_id,step=step,status=status,message=message,execution_time=execution_time))
    def run(self, invoice_id: UUID, mime_type: str) -> None:
        """Process one invoice in a background-safe independent database session."""
        started=time.perf_counter(); session=SessionLocal()
        try:
            invoice=session.get(Invoice,invoice_id)
            if invoice is None or invoice.status == InvoiceStatus.CANCELLED: return
            invoice.ocr_status=OCRStatus.PROCESSING; self._log(session,invoice.id,"OCR_STARTED","processing"); session.commit()
            ocr_started=time.perf_counter(); response=self._factory.document_ai().process_document(__import__('pathlib').Path(invoice.source_filepath or ""),mime_type)
            if not response["raw_text"].strip(): raise ValueError("Document AI returned no text.")
            parsed=self._parser.parse(response["document"]); parse_ms=round((time.perf_counter()-ocr_started)*1000,2)
            self._log(session,invoice.id,"PARSER_STARTED","processing")
            if parsed.supplier_name:
                supplier=session.scalar(select(Supplier).where(Supplier.gst_number==parsed.supplier_gst)) if parsed.supplier_gst else None
                if supplier is None: supplier=Supplier(supplier_code=f"OCR-{uuid4().hex[:10]}",supplier_name=parsed.supplier_name,gst_number=parsed.supplier_gst)
                session.add(supplier); session.flush(); invoice.supplier_id=supplier.id
            invoice.invoice_number=parsed.invoice_number or invoice.invoice_number; invoice.invoice_date=parsed.invoice_date or invoice.invoice_date; invoice.due_date=parsed.due_date; invoice.subtotal=parsed.subtotal; invoice.discount=parsed.discount; invoice.cgst=parsed.cgst; invoice.sgst=parsed.sgst; invoice.igst=parsed.igst; invoice.tax=parsed.tax; invoice.grand_total=parsed.grand_total; invoice.currency=parsed.currency; invoice.notes=parsed.notes; invoice.ocr_status=OCRStatus.COMPLETED; invoice.status=InvoiceStatus.PENDING_REVIEW
            session.add(OCRResult(invoice_id=invoice.id,provider="google_document_ai",raw_text=response["raw_text"],structured_json={"invoice":parsed.to_dict(),"document_ai":response["raw_response"]},confidence=parsed.confidence,processing_time=Decimal(str(response["latency_ms"]/1000)),status=OCRStatus.COMPLETED))
            for line in parsed.line_items: session.add(InvoiceItem(invoice_id=invoice.id,line_number=line.line_number,ocr_product_name=line.product_name,barcode=line.barcode,quantity=line.quantity,unit=line.unit,mrp=line.mrp,purchase_price=line.purchase_price,selling_price=line.selling_price,discount=line.discount,tax=line.gst,line_total=line.line_total,confidence_score=line.confidence,remarks=line.raw_ocr_text))
            self._log(session,invoice.id,"OCR_COMPLETED","completed",execution_time=Decimal(str(response["latency_ms"]/1000))); self._log(session,invoice.id,"PARSER_COMPLETED","completed",execution_time=Decimal(str(parse_ms/1000))); self._log(session,invoice.id,"DATABASE_UPDATED","completed",execution_time=Decimal(str((time.perf_counter()-started))))
            session.commit()
        except Exception as error:
            session.rollback(); invoice=session.get(Invoice,invoice_id)
            if invoice: invoice.ocr_status=OCRStatus.FAILED; self._log(session,invoice_id,"OCR_FAILED","failed","OCR pipeline failed."); session.commit()
        finally: session.close()
