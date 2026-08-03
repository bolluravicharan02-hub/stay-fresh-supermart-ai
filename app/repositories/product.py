"""Product repository."""
from app.models.product import Product
from app.repositories.base import BaseRepository
class ProductRepository(BaseRepository[Product]):
 model=Product; sortable_fields=frozenset({"product_code","product_name","created_at","updated_at"}); filterable_fields=frozenset({"barcode","product_code","brand","category","is_active"})
