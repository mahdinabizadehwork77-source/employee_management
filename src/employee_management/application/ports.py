from typing import Protocol, TypeVar, Generic
from dataclasses import dataclass
from uuid import UUID
from contextlib import AbstractAsyncContextManager

T = TypeVar("T")
@dataclass(frozen=True)
class Query:
    offset: int = 0
    limit: int = 50
    search: str = ""
    sort: str = "id"
    descending: bool = False
    filters: tuple[tuple[str, str], ...] = ()

class Repository(Protocol, Generic[T]):
    async def get(self, id: UUID) -> T | None: ...
    async def list(self, query: Query) -> list[T]: ...
    async def add(self, entity: T) -> None: ...
    async def update(self, entity: T) -> None: ...
    async def delete(self, id: UUID) -> None: ...

class UnitOfWork(Protocol):
    def repository(self, entity_type: type[T]) -> Repository[T]: ...
    async def commit(self) -> None: ...

class UnitOfWorkFactory(Protocol):
    def __call__(self) -> AbstractAsyncContextManager[UnitOfWork]: ...
