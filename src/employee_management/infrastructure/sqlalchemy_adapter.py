from contextlib import asynccontextmanager
from .mapping import MODELS, encode, decode, validate_query
from ..domain.entities import Conflict

def factory(engine, use_sqlmodel=False):
    from sqlalchemy import MetaData, Table, select, insert, update, delete, cast, Text, func, or_
    from sqlalchemy.ext.asyncio import async_sessionmaker
    from sqlalchemy.orm import registry
    from dataclasses import fields
    from uuid import UUID
    from decimal import Decimal
    from datetime import date
    from sqlalchemy.exc import IntegrityError
    if use_sqlmodel:
        from sqlmodel.ext.asyncio.session import AsyncSession
        sessions = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    else:
        sessions = async_sessionmaker(engine, expire_on_commit=False)
    metadata = MetaData()
    mapper_registry = registry()
    models = {}
    async def initialize():
        async with engine.begin() as conn:
            await conn.run_sync(metadata.reflect)
        for cls, (table_name, _) in MODELS.items():
            if use_sqlmodel:
                from sqlmodel import SQLModel, Field
                attrs = {"__module__": __name__, "__tablename__": table_name, "__annotations__": {f.name: f.type for f in fields(cls)}, "id": Field(primary_key=True)}
                models[cls] = type(cls.__name__ + "SQLModel", (SQLModel,), attrs, table=True)
            else:
                model = type(cls.__name__ + "Row", (), {})
                mapper_registry.map_imperatively(model, metadata.tables[table_name])
                models[cls] = model
    class Repo:
        def __init__(self, session, cls):
            self.session, self.cls = session, cls
            self.model = models[cls]
            self.table = self.model.__table__
        async def get(self, id):
            row = await self.session.get(self.model,id)
            return decode(self.cls,{f.name:getattr(row,f.name) for f in fields(self.cls)}) if row else None
        async def list(self,q):
            validate_query(self.cls,q)
            t = self.table
            stmt = select(self.model)
            if q.search:
                stmt = stmt.where(or_(*(func.strpos(func.lower(t.c[f]),q.search.lower()) > 0 for f in MODELS[self.cls][1])))
            for k,v in q.filters: stmt = stmt.where(cast(t.c[k],Text)==v)
            stmt = stmt.order_by(t.c[q.sort].desc() if q.descending else t.c[q.sort].asc(),t.c.id).offset(q.offset).limit(q.limit)
            result = await self.session.execute(stmt)
            return [decode(self.cls,{f.name:getattr(row,f.name) for f in fields(self.cls)}) for row in result.scalars()]
        async def add(self,e): self.session.add(self.model(**encode(e)))
        async def update(self,e):
            data=encode(e); id=data.pop("id")
            await self.session.execute(update(self.model).where(self.model.id==id).values(**data))
        async def delete(self,id): await self.session.execute(delete(self.model).where(self.model.id==id))
    class Uow:
        def __init__(self, session): self.session=session
        def repository(self,cls): return Repo(self.session,cls)
        async def commit(self): await self.session.commit()
    @asynccontextmanager
    async def open_uow():
        async with sessions() as session:
            try: yield Uow(session)
            except IntegrityError as exc: raise Conflict("Database constraint violation") from exc
            finally: await session.rollback()
    return open_uow, initialize
