"""Idempotently seed a development database with representative Stage 2 records."""
from __future__ import annotations
from datetime import date
from decimal import Decimal
from sqlalchemy import select
from app.db.session import SessionLocal
from app.models import Invoice, InvoiceItem, Product, Supplier
from app.models.enums import MatchStatus
from app.repositories import InvoiceItemRepository, InvoiceRepository, ProductRepository, SupplierRepository
def seed() -> None:
    """Create demo supplier, products, invoice, and invoice items when absent."""
    session=SessionLocal()
    try:
        supplier_repo=SupplierRepository(session); product_repo=ProductRepository(session); invoice_repo=InvoiceRepository(session); item_repo=InvoiceItemRepository(session)
        supplier=session.scalar(select(Supplier).where(Supplier.supplier_code == "DEMO-001"))
        if supplier is None:
            supplier=supplier_repo.create({"supplier_code":"DEMO-001","supplier_name":"Fresh Foods Distributors","gst_number":"33ABCDE1234F1Z5","phone":"+919000000000","email":"demo@freshfoods.example","city":"Villupuram","state":"Tamil Nadu"}, commit=False)
        product_data=[{"barcode":"890100000001","product_code":"RICE-5KG","product_name":"Premium Rice 5 KG","brand":"Stay Fresh","category":"Grocery","unit":"bag","mrp":Decimal("450.00"),"purchase_price":Decimal("400.00"),"selling_price":Decimal("440.00"),"gst_percentage":Decimal("5.00"),"google_sheet_row":2},{"barcode":"890100000002","product_code":"OIL-1L","product_name":"Sunflower Oil 1 L","brand":"Stay Fresh","category":"Grocery","unit":"bottle","mrp":Decimal("150.00"),"purchase_price":Decimal("120.00"),"selling_price":Decimal("145.00"),"gst_percentage":Decimal("5.00"),"google_sheet_row":3}]
        for payload in product_data:
            if session.scalar(select(Product).where(Product.product_code == payload["product_code"])) is None: product_repo.create(payload, commit=False)
        invoice=session.scalar(select(Invoice).where(Invoice.supplier_id == supplier.id, Invoice.invoice_number == "DEMO-INV-001"))
        if invoice is None:
            invoice=invoice_repo.create({"supplier_id":supplier.id,"invoice_number":"DEMO-INV-001","invoice_date":date.today(),"subtotal":Decimal("520.00"),"tax":Decimal("26.00"),"cgst":Decimal("13.00"),"sgst":Decimal("13.00"),"grand_total":Decimal("546.00")}, commit=False)
            item_repo.create({"invoice_id":invoice.id,"line_number":1,"ocr_product_name":"Premium Rice 5 KG","matched_product_name":"Premium Rice 5 KG","matched_product_code":"RICE-5KG","barcode":"890100000001","quantity":Decimal("1.000"),"unit":"bag","purchase_price":Decimal("400.00"),"selling_price":Decimal("440.00"),"mrp":Decimal("450.00"),"line_total":Decimal("400.00"),"confidence_score":Decimal("0.9800"),"match_status":MatchStatus.MATCHED}, commit=False)
            item_repo.create({"invoice_id":invoice.id,"line_number":2,"ocr_product_name":"Sunflower Oil 1 L","matched_product_name":"Sunflower Oil 1 L","matched_product_code":"OIL-1L","barcode":"890100000002","quantity":Decimal("1.000"),"unit":"bottle","purchase_price":Decimal("120.00"),"selling_price":Decimal("145.00"),"mrp":Decimal("150.00"),"line_total":Decimal("120.00"),"confidence_score":Decimal("0.9700"),"match_status":MatchStatus.MATCHED}, commit=False)
        session.commit(); print("Development database seeded successfully.")
    except Exception:
        session.rollback(); raise
    finally: session.close()
if __name__ == "__main__": seed()
