"""Upload validation, parser, and mocked Document AI pipeline-unit tests."""
from __future__ import annotations
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock
import pytest
from fastapi import UploadFile
from starlette.datastructures import Headers
from app.core.config import Settings
from app.integrations.exceptions import StorageError
from app.integrations.storage.service import StorageService
from app.parsers.invoice_parser import OCRParser
from app.uploads.service import UploadService
class BytesUpload:
    """Minimal async upload double with predictable chunk reads."""
    def __init__(self, name: str, data: bytes, content_type: str): self.filename=name; self.content_type=content_type; self._data=data; self._read=False
    async def read(self, _: int) -> bytes:
        if self._read: return b""
        self._read=True; return self._data
    async def close(self) -> None: return None

def test_upload_service_accepts_pdf_and_generates_checksum(tmp_path: Path) -> None:
    """Upload service streams a signed PDF into secure managed storage."""
    settings=Settings(upload_directory=tmp_path/"uploads",temp_directory=tmp_path/"tmp",max_upload_size=1000)
    metadata=__import__("asyncio").run(UploadService(settings,StorageService(settings)).save(BytesUpload("invoice.pdf",b"%PDF-1.4\nbody","application/pdf")))
    assert metadata.stored_path.exists() and len(metadata.sha256)==64

def test_upload_service_rejects_extension_content_mismatch(tmp_path: Path) -> None:
    """Executable payloads disguised using invoice extensions are rejected."""
    settings=Settings(upload_directory=tmp_path/"uploads",temp_directory=tmp_path/"tmp")
    with pytest.raises(StorageError): __import__("asyncio").run(UploadService(settings,StorageService(settings)).save(BytesUpload("invoice.pdf",b"MZ executable","application/pdf")))

def test_invoice_parser_preserves_line_item_source_values() -> None:
    """Parser maps Document AI entities and retains OCR product text and confidence."""
    property_=lambda type_,text: SimpleNamespace(type_=type_,mention_text=text,confidence=0.9)
    line=SimpleNamespace(type_="line_item",mention_text="Rice 5 KG",confidence=0.8,properties=[property_("description","Rice 5 KG"),property_("quantity","2"),property_("unit_price","100"),property_("line_item_amount","200")])
    document=SimpleNamespace(entities=[SimpleNamespace(type_="supplier_name",mention_text="Fresh Supplier",confidence=.95),SimpleNamespace(type_="invoice_id",mention_text="INV-42",confidence=.95),SimpleNamespace(type_="invoice_date",mention_text="2026-08-03",confidence=.95),SimpleNamespace(type_="total_amount",mention_text="200.00",confidence=.95),line])
    parsed=OCRParser().parse(document)
    assert parsed.invoice_number == "INV-42"; assert parsed.grand_total == Decimal("200.00")
    assert parsed.line_items[0].product_name == "Rice 5 KG"; assert parsed.line_items[0].line_total == Decimal("200")
