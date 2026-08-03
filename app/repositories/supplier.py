"""Supplier repository."""
from app.models.supplier import Supplier
from app.repositories.base import BaseRepository
class SupplierRepository(BaseRepository[Supplier]):
 model=Supplier; sortable_fields=frozenset({"supplier_code","supplier_name","created_at","updated_at"}); filterable_fields=frozenset({"supplier_code","supplier_name","gst_number","is_active"})
