"""Processing log repository."""
from app.models.processing_log import ProcessingLog
from app.repositories.base import BaseRepository
class ProcessingLogRepository(BaseRepository[ProcessingLog]):
 model=ProcessingLog; sortable_fields=frozenset({"step","status","created_at"}); filterable_fields=frozenset({"invoice_id","step","status"})
