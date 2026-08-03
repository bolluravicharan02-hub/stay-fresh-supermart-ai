"""Invoice item repository."""
from app.models.invoice_item import InvoiceItem
from app.repositories.base import BaseRepository
class InvoiceItemRepository(BaseRepository[InvoiceItem]):
 model=InvoiceItem; sortable_fields=frozenset({"line_number","created_at","updated_at"}); filterable_fields=frozenset({"invoice_id","barcode","matched_product_code","match_status"})
