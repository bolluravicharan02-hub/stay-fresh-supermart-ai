"""Document AI invoice line-item extraction and normalization."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
from typing import Any
@dataclass(slots=True)
class ParsedLineItem:
    """Original invoice line values extracted from Document AI."""
    line_number: int; product_name: str; barcode: str | None = None; quantity: Decimal = Decimal("1"); unit: str | None = None; mrp: Decimal = Decimal("0"); purchase_price: Decimal = Decimal("0"); selling_price: Decimal = Decimal("0"); discount: Decimal = Decimal("0"); gst: Decimal = Decimal("0"); line_total: Decimal = Decimal("0"); raw_ocr_text: str | None = None; confidence: Decimal | None = None
    def to_dict(self) -> dict[str, Any]:
        """Return JSON-safe original OCR values."""
        result=asdict(self)
        for key,value in result.items():
            if isinstance(value, Decimal): result[key]=str(value)
        return result
class LineItemParser:
    """Extracts line-item fields without performing product-master matching."""
    _aliases={"description":"product_name","item":"product_name","product":"product_name","product_name":"product_name","barcode":"barcode","quantity":"quantity","unit":"unit","unit_of_measure":"unit","unit_price":"purchase_price","purchase_price":"purchase_price","selling_price":"selling_price","mrp":"mrp","discount":"discount","tax":"gst","tax_amount":"gst","line_item_amount":"line_total","amount":"line_total"}
    @staticmethod
    def _decimal(value: str | None, default: Decimal = Decimal("0")) -> Decimal:
        """Convert common OCR monetary strings to Decimal without float precision loss."""
        if not value: return default
        cleaned=value.replace(",", "").replace("₹", "").replace("INR", "").strip()
        try: return Decimal(cleaned)
        except InvalidOperation: return default
    @staticmethod
    def _text(entity: Any) -> str | None:
        return getattr(entity, "mention_text", None) or getattr(entity, "normalized_value", None) and str(getattr(entity.normalized_value, "text", ""))
    def parse(self, document: Any) -> list[ParsedLineItem]:
        """Extract `line_item` entities from a Document AI document response."""
        result=[]
        for entity in getattr(document, "entities", []):
            if getattr(entity, "type_", "").lower() not in {"line_item", "line-item"}: continue
            fields: dict[str,str|None]={}; confidences=[]
            for property_ in getattr(entity, "properties", []):
                target=self._aliases.get(getattr(property_, "type_", "").lower())
                if target: fields[target]=self._text(property_); confidences.append(getattr(property_, "confidence", 0.0))
            raw=self._text(entity) or fields.get("product_name")
            if not fields.get("product_name"): continue
            confidence=Decimal(str(sum(confidences)/len(confidences))) if confidences else Decimal(str(getattr(entity,"confidence",0.0)))
            result.append(ParsedLineItem(len(result)+1, fields["product_name"] or "", fields.get("barcode"), self._decimal(fields.get("quantity"), Decimal("1")), fields.get("unit"), self._decimal(fields.get("mrp")), self._decimal(fields.get("purchase_price")), self._decimal(fields.get("selling_price")), self._decimal(fields.get("discount")), self._decimal(fields.get("gst")), self._decimal(fields.get("line_total")), raw, confidence))
        return result
