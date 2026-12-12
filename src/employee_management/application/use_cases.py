from dataclasses import replace
from uuid import uuid4, UUID
from .ports import UnitOfWorkFactory, Query
from ..domain.entities import Department, Position, Employee, NotFound

class Management:
    def __init__(self, factory: UnitOfWorkFactory, entity_type: type):
        self.factory, self.entity_type = factory, entity_type

    async def _references(self, uow, entity):
        if isinstance(entity, Employee):
            for cls, id in [(Department, entity.department_id), (Position, entity.position_id)]:
                if not await uow.repository(cls).get(id): raise NotFound(f"{cls.__name__} not found")

    async def create(self, data):
        entity = self.entity_type(id=uuid4(), **data)
        async with self.factory() as uow:
            await self._references(uow, entity)
            await uow.repository(self.entity_type).add(entity)
            await uow.commit()
        return entity

    async def get(self, id: UUID):
        async with self.factory() as uow:
            entity = await uow.repository(self.entity_type).get(id)
            if entity is None: raise NotFound("Record not found")
            return entity

    async def list(self, query: Query):
        async with self.factory() as uow:
            return await uow.repository(self.entity_type).list(query)

    async def update(self, id, data):
        async with self.factory() as uow:
            repo = uow.repository(self.entity_type)
            current = await repo.get(id)
            if current is None: raise NotFound("Record not found")
            entity = replace(current, **data)
            await self._references(uow, entity)
            await repo.update(entity)
            await uow.commit()
            return entity

    async def delete(self, id):
        async with self.factory() as uow:
            repo = uow.repository(self.entity_type)
            if not await repo.get(id): raise NotFound("Record not found")
            await repo.delete(id)
            await uow.commit()
