"""Database-backed lifecycle and matching enumerations."""
from enum import StrEnum
class InvoiceStatus(StrEnum): DRAFT="draft"; PENDING_REVIEW="pending_review"; APPROVED="approved"; REJECTED="rejected"; CANCELLED="cancelled"
class OCRStatus(StrEnum): PENDING="pending"; PROCESSING="processing"; COMPLETED="completed"; FAILED="failed"
class MatchingStatus(StrEnum): PENDING="pending"; PROCESSING="processing"; COMPLETED="completed"; REVIEW_REQUIRED="review_required"; FAILED="failed"
class AutomationStatus(StrEnum): NOT_QUEUED="not_queued"; QUEUED="queued"; PROCESSING="processing"; COMPLETED="completed"; FAILED="failed"
class MatchStatus(StrEnum): UNMATCHED="unmatched"; MATCHED="matched"; REVIEW_REQUIRED="review_required"; REJECTED="rejected"
