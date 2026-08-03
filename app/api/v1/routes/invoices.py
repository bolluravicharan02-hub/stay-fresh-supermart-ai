"""Invoice upload, OCR progress, and result retrieval endpoints."""
from __future__ import annotations
import time
from datetime import date
from decimal import Decimal
from uuid import UUID, uuid4
from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile
from sqlalchemy import select
from app.db.session import SessionLocal
from app.integrations.factory import integration_factory
from app.models import Invoice, ProcessingLog, Supplier
from app.models.enums import InvoiceStatus
from app.uploads.pipeline import InvoiceOCRPipeline
from app.uploads.service import UploadService
router=APIRouter(prefix="/invoices",tags=["Invoices"])
def _placeholder_supplier(session) -> Supplier:
    supplier=Supplier(supplier_code=f"UPLOAD-{uuid4().hex[:10]}",supplier_name="Pending OCR Supplier")
    session.add(supplier); session.flush(); return supplier
@router.post("/upload", status_code=202)
async def upload_invoice(background_tasks: BackgroundTasks, file: UploadFile = File(...)) -> dict[str, object]:
    """Stream, persist, and asynchronously queue a supplier invoice for OCR."""
    started=time.perf_counter(); service=UploadService(integration_factory._settings,integration_factory.storage()); session=SessionLocal()
    try:
        metadata=await service.save(file); supplier=_placeholder_supplier(session)
        duplicate=session.scalar(select(ProcessingLog).where(ProcessingLog.step == "UPLOAD_COMPLETED", ProcessingLog.message == f"sha256={metadata.sha256}"))
        if duplicate: raise HTTPException(409,"Duplicate uploaded invoice.")
        invoice=Invoice(invoice_number=f"PENDING-{uuid4().hex[:12]}",supplier_id=supplier.id,invoice_date=date.today(),source_filename=metadata.original_filename,source_filepath=str(metadata.stored_path),status=InvoiceStatus.DRAFT)
        session.add(invoice); session.flush(); session.add(ProcessingLog(invoice_id=invoice.id,step="UPLOAD_STARTED",status="started")); session.add(ProcessingLog(invoice_id=invoice.id,step="UPLOAD_COMPLETED",status="completed",message=f"sha256={metadata.sha256}")); session.commit()
        background_tasks.add_task(InvoiceOCRPipeline().run,invoice.id,metadata.content_type)
        return {"invoice_id":str(invoice.id),"upload_id":metadata.sha256,"filename":metadata.original_filename,"status":"queued","processing_time_ms":round((time.perf_counter()-started)*1000,2)}
    finally: session.close()
@router.get("/{invoice_id}/status")
def invoice_status(invoice_id: UUID) -> dict[str, object]:
    """Return current OCR pipeline step and elapsed persisted processing time."""
    session=SessionLocal()
    try:
        invoice=session.get(Invoice,invoice_id)
        if not invoice: raise HTTPException(404,"Invoice not found")
        logs=list(session.scalars(select(ProcessingLog).where(ProcessingLog.invoice_id==invoice_id).order_by(ProcessingLog.created_at)))
        return {"invoice_id":str(invoice.id),"status":invoice.status.value,"ocr_status":invoice.ocr_status.value,"current_step":logs[-1].step if logs else "UPLOADED","progress":100 if invoice.ocr_status.value=="completed" else 0,"processing_time_seconds":sum(float(log.execution_time or 0) for log in logs)}
    finally: session.close()
@router.get("/{invoice_id}/ocr")
def invoice_ocr(invoice_id: UUID) -> dict[str, object]:
    """Return authorized persisted OCR source text, structured parse, and line items."""
    session=SessionLocal()
    try:
        invoice=session.get(Invoice,invoice_id)
        if not invoice: raise HTTPException(404,"Invoice not found")
        result=invoice.ocr_result
        if not result: raise HTTPException(409,"OCR result is not available")
        return {"invoice_id":str(invoice.id),"raw_ocr":result.raw_text,"structured_json":result.structured_json,"confidence":str(result.confidence) if result.confidence is not None else None,"invoice":{"invoice_number":invoice.invoice_number,"supplier_id":str(invoice.supplier_id),"grand_total":str(invoice.grand_total)},"line_items":[{"line_number":item.line_number,"ocr_product_name":item.ocr_product_name,"barcode":item.barcode,"quantity":str(item.quantity),"line_total":str(item.line_total),"confidence":str(item.confidence_score) if item.confidence_score is not None else None,"raw_ocr_text":item.remarks} for item in invoice.items]}
    finally: session.close()
@router.post("/{invoice_id}/cancel", status_code=202)
def cancel_invoice_processing(invoice_id: UUID) -> dict[str, str]:
    """Request cancellation; queued workers exit before OCR when they observe this state."""
    session=SessionLocal()
    try:
        invoice=session.get(Invoice,invoice_id)
        if not invoice: raise HTTPException(404,"Invoice not found")
        invoice.status=InvoiceStatus.CANCELLED; session.add(ProcessingLog(invoice_id=invoice_id,step="CANCELLED",status="cancelled")); session.commit()
        return {"invoice_id":str(invoice_id),"status":"cancelled"}
    finally: session.close()
@router.post("/{invoice_id}/retry", status_code=202)
def retry_invoice_ocr(invoice_id: UUID, background_tasks: BackgroundTasks) -> dict[str, str]:
    """Requeue a failed OCR job when its retained source document still exists."""
    session=SessionLocal()
    try:
        invoice=session.get(Invoice,invoice_id)
        if not invoice: raise HTTPException(404,"Invoice not found")
        if not invoice.source_filepath or not __import__('pathlib').Path(invoice.source_filepath).is_file(): raise HTTPException(409,"Stored source document is unavailable")
        invoice.status=InvoiceStatus.DRAFT; session.add(ProcessingLog(invoice_id=invoice_id,step="OCR_RETRY_QUEUED",status="queued")); session.commit()
        suffix=__import__('pathlib').Path(invoice.source_filepath).suffix.lower(); mime={".pdf":"application/pdf",".png":"image/png",".jpg":"image/jpeg",".jpeg":"image/jpeg",".webp":"image/webp"}[suffix]
        background_tasks.add_task(InvoiceOCRPipeline().run,invoice.id,mime)
        return {"invoice_id":str(invoice_id),"status":"queued"}
    finally: session.close()
