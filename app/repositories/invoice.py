"""Invoice repository."""
from app.models.invoice import Invoice
from app.repositories.base import BaseRepository
class InvoiceRepository(BaseRepository[Invoice]):
 model=Invoice; sortable_fields=frozenset({"invoice_number","invoice_date","status","created_at","updated_at"}); filterable_fields=frozenset({"supplier_id","invoice_number","status","ocr_status","matching_status","automation_status","invoice_date"})
