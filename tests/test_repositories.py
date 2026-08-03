"""Repository CRUD, pagination, bulk, and transaction tests."""
from decimal import Decimal
import pytest
from sqlalchemy.orm import Session
from app.models.supplier import Supplier
from app.repositories.product import ProductRepository
from app.repositories.supplier import SupplierRepository

def test_supplier_repository_crud_and_soft_delete(db_session: Session) -> None:
    """Repository creates, updates, reads, and soft-deletes an entity."""
    repository=SupplierRepository(db_session)
    supplier=repository.create({"supplier_code":"SUP-R1","supplier_name":"Repository Supplier"})
    assert repository.get(supplier.id) is not None
    repository.update(supplier, {"city":"Villupuram"})
    assert repository.get_or_raise(supplier.id).city == "Villupuram"
    repository.delete(supplier)
    assert repository.get(supplier.id) is None
    assert repository.get(supplier.id, include_deleted=True) is not None

def test_product_repository_pagination_bulk_and_transaction(db_session: Session) -> None:
    """Repository supports bulk insertion, filtering, sorting, and rollback."""
    repository=ProductRepository(db_session)
    repository.bulk_insert([{"product_code":"P-002","product_name":"Product 2","mrp":Decimal("2.00"),"purchase_price":Decimal("1.00"),"selling_price":Decimal("1.50"),"gst_percentage":Decimal("5")},{"product_code":"P-001","product_name":"Product 1","mrp":Decimal("2.00"),"purchase_price":Decimal("1.00"),"selling_price":Decimal("1.50"),"gst_percentage":Decimal("5")}])
    products,total=repository.list(sort_by="product_code", descending=False, page=1, page_size=10, filters={"is_active":True})
    assert total == 2
    assert [product.product_code for product in products] == ["P-001", "P-002"]
    with pytest.raises(RuntimeError):
        with repository.transaction():
            repository.create({"product_code":"ROLLBACK","product_name":"Rollback"}, commit=False)
            raise RuntimeError("force rollback")
    assert repository.list(filters={"product_code":"ROLLBACK"})[1] == 0
