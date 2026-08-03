"""OCR result repository."""
from app.models.ocr_result import OCRResult
from app.repositories.base import BaseRepository
class OCRRepository(BaseRepository[OCRResult]):
 model=OCRResult; sortable_fields=frozenset({"created_at","updated_at","status"}); filterable_fields=frozenset({"invoice_id","provider","status"})
