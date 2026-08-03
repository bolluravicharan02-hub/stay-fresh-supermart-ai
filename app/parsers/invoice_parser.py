"""Document AI invoice header and structured output parser."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any
from app.parsers.line_item_parser import LineItemParser, ParsedLineItem
@dataclass(slots=True)
class ParsedInvoice:
    supplier_name: str | None; supplier_gst: str | None; invoice_number: str | None; invoice_date: date | None; due_date: date | None; subtotal: Decimal; discount: Decimal; cgst: Decimal; sgst: Decimal; igst: Decimal; tax: Decimal; grand_total: Decimal; currency: str; notes: str | None; confidence: Decimal | None; line_items: list[ParsedLineItem]
    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-safe representation preserving parsed source values."""
        data=asdict(self)
        for key,value in list(data.items()):
            if isinstance(value, Decimal): data[key]=str(value)
            elif isinstance(value, date): data[key]=value.isoformat()
        data["line_items"]=[item.to_dict() for item in self.line_items]
        return data
class OCRParser:
    """Maps generic Document AI invoice entities into the internal invoice contract."""
    _aliases={"supplier_name":"supplier_name","supplier_tax_id":"supplier_gst","supplier_gstin":"supplier_gst","invoice_id":"invoice_number","invoice_number":"invoice_number","invoice_date":"invoice_date","due_date":"due_date","net_amount":"subtotal","subtotal":"subtotal","total_discount":"discount","discount":"discount","cgst":"cgst","sgst":"sgst","igst":"igst","total_tax_amount":"tax","tax_amount":"tax","total_amount":"grand_total","invoice_total":"grand_total","currency":"currency","payment_terms":"notes"}
    def __init__(self, line_item_parser: LineItemParser | None = None) -> None: self._line_items=line_item_parser or LineItemParser()
    @staticmethod
    def _decimal(value: str | None) -> Decimal:
        try: return Decimal((value or "0").replace(",", "").replace("₹", "").replace("INR", "").strip())
        except InvalidOperation: return Decimal("0")
    @staticmethod
    def _date(value: str | None) -> date | None:
        if not value: return None
        for pattern in ("%Y-%m-%d","%d/%m/%Y","%d-%m-%Y","%m/%d/%Y"):
            try: return __import__("datetime").datetime.strptime(value.strip(),pattern).date()
            except ValueError: pass
        return None
    def parse(self, document: Any) -> ParsedInvoice:
        """Parse invoice headers, preserve entity confidence, and extract line items."""
        values: dict[str,str|None]={}; scores=[]
        for entity in getattr(document,"entities",[]):
            target=self._aliases.get(getattr(entity,"type_","").lower())
            if target:
                values[target]=getattr(entity,"mention_text",None); scores.append(getattr(entity,"confidence",0.0))
        invoice=ParsedInvoice(values.get("supplier_name"),values.get("supplier_gst"),values.get("invoice_number"),self._date(values.get("invoice_date")),self._date(values.get("due_date")),self._decimal(values.get("subtotal")),self._decimal(values.get("discount")),self._decimal(values.get("cgst")),self._decimal(values.get("sgst")),self._decimal(values.get("igst")),self._decimal(values.get("tax")),self._decimal(values.get("grand_total")),(values.get("currency") or "INR").upper()[:3],values.get("notes"),Decimal(str(sum(scores)/len(scores))) if scores else None,self._line_items.parse(document))
        if invoice.due_date and invoice.invoice_date and invoice.due_date < invoice.invoice_date: invoice.due_date=None
        return invoice
