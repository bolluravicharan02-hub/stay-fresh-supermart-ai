"""Generic SQLAlchemy repository with safe filtering, pagination, and transactions."""
from __future__ import annotations
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any, Generic, TypeVar
from uuid import UUID
from sqlalchemy import Select, func, select, update
from sqlalchemy.orm import Session
from app.db.base import UUIDTimestampSoftDeleteModel
ModelT = TypeVar("ModelT", bound=UUIDTimestampSoftDeleteModel)
class BaseRepository(Generic[ModelT]):
    """Reusable repository that keeps persistence logic outside services and routes."""
    model: type[ModelT]
    sortable_fields: frozenset[str] = frozenset({"id", "created_at", "updated_at"})
    filterable_fields: frozenset[str] = frozenset()
    def __init__(self, session: Session) -> None: self.session = session
    @contextmanager
    def transaction(self) -> Iterator[None]:
        """Provide a transaction, using a nested savepoint when one is already active."""
        context = self.session.begin_nested() if self.session.in_transaction() else self.session.begin()
        with context: yield
    def get(self, entity_id: UUID, *, include_deleted: bool = False) -> ModelT | None:
        query=select(self.model).where(self.model.id == entity_id)
        if not include_deleted: query=query.where(self.model.deleted_at.is_(None))
        return self.session.scalar(query)
    def get_or_raise(self, entity_id: UUID) -> ModelT:
        entity=self.get(entity_id)
        if entity is None: raise LookupError(f"{self.model.__name__} {entity_id} was not found")
        return entity
    def create(self, values: Mapping[str, Any], *, commit: bool = True) -> ModelT:
        entity=self.model(**dict(values)); self.session.add(entity); self.session.flush()
        if commit: self.session.commit(); self.session.refresh(entity)
        return entity
    def update(self, entity: ModelT, values: Mapping[str, Any], *, commit: bool = True) -> ModelT:
        for field, value in values.items():
            if not hasattr(entity, field): raise ValueError(f"Unknown {self.model.__name__} field: {field}")
            setattr(entity, field, value)
        self.session.flush()
        if commit: self.session.commit(); self.session.refresh(entity)
        return entity
    def delete(self, entity: ModelT, *, hard: bool = False, commit: bool = True) -> None:
        if hard: self.session.delete(entity)
        else: entity.deleted_at = datetime.now(UTC)
        self.session.flush()
        if commit: self.session.commit()
    def list(self, *, filters: Mapping[str, Any] | None = None, sort_by: str = "created_at", descending: bool = True, page: int = 1, page_size: int = 50, include_deleted: bool = False) -> tuple[list[ModelT], int]:
        if page < 1 or page_size < 1 or page_size > 500: raise ValueError("page must be >= 1 and page_size must be between 1 and 500")
        if sort_by not in self.sortable_fields: raise ValueError(f"Unsupported sort field: {sort_by}")
        statement: Select[Any] = select(self.model)
        predicates=[]
        if not include_deleted: predicates.append(self.model.deleted_at.is_(None))
        for name, value in (filters or {}).items():
            if name not in self.filterable_fields: raise ValueError(f"Unsupported filter field: {name}")
            if value is not None: predicates.append(getattr(self.model, name) == value)
        if predicates: statement=statement.where(*predicates)
        total=self.session.scalar(select(func.count()).select_from(statement.subquery())) or 0
        order_column=getattr(self.model, sort_by); statement=statement.order_by(order_column.desc() if descending else order_column.asc()).offset((page-1)*page_size).limit(page_size)
        return list(self.session.scalars(statement)), total
    def bulk_insert(self, values: Sequence[Mapping[str, Any]], *, commit: bool = True) -> int:
        if not values: return 0
        self.session.bulk_insert_mappings(self.model, [dict(row) for row in values])
        if commit: self.session.commit()
        else: self.session.flush()
        return len(values)
    def bulk_update(self, values: Sequence[Mapping[str, Any]], *, commit: bool = True) -> int:
        if not values: return 0
        self.session.bulk_update_mappings(self.model, [dict(row) for row in values])
        if commit: self.session.commit()
        else: self.session.flush()
        return len(values)
    def rollback(self) -> None: self.session.rollback()
