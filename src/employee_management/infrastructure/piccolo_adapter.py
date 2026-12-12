from contextlib import asynccontextmanager
from functools import reduce
from operator import or_
from urllib.parse import urlparse, unquote
from .mapping import MODELS, encode, decode, validate_query
from ..domain.entities import Department, Position, Employee, Conflict

async def setup(url):
    from piccolo.engine.postgres import PostgresEngine
    from piccolo.table import Table
    from piccolo.columns import UUID, Text, Numeric, Date
    from asyncpg import IntegrityConstraintViolationError
    u=urlparse(url)
    engine=PostgresEngine(config={"database":u.path[1:],"user":unquote(u.username or ""),"password":unquote(u.password or ""),"host":u.hostname,"port":u.port or 5432})
    def model(cls,cols):
        return type(cls.__name__+"Row",(Table,),{"id":UUID(primary_key=True),**cols},tablename=MODELS[cls][0],db=engine)
    models={
        Department:model(Department,{"name":Text(),"description":Text()}),
        Position:model(Position,{"title":Text(),"base_salary":Numeric(digits=(18,2))}),
        Employee:model(Employee,{"first_name":Text(),"last_name":Text(),"email":Text(),"salary":Numeric(digits=(18,2)),"hire_date":Date(),"department_id":UUID(),"position_id":UUID(),"status":Text()})
    }
    class Repo:
        def __init__(self,cls): self.cls,self.m=cls,models[cls]
        async def get(self,id):
            rows=await self.m.select().where(self.m.id==id).limit(1)
            return decode(self.cls,rows[0]) if rows else None
        async def list(self,q):
            validate_query(self.cls,q)
            query=self.m.select()
            if q.search: query=query.where(reduce(or_,(getattr(self.m,f).ilike("%"+q.search+"%") for f in MODELS[self.cls][1])))
            from dataclasses import fields
            from uuid import UUID as UUIDType
            from decimal import Decimal
            from datetime import date
            types={f.name:f.type for f in fields(self.cls)}
            for k,v in q.filters:
                typ=types[k]
                value=date.fromisoformat(v) if typ is date else typ(v) if typ in (UUIDType,Decimal) else v
                query=query.where(getattr(self.m,k)==value)
            rows=await query.order_by(getattr(self.m,q.sort),ascending=not q.descending).offset(q.offset).limit(q.limit)
            return [decode(self.cls,r) for r in rows]
        async def add(self,e): await self.m.insert(self.m(**encode(e)))
        async def update(self,e):
            data=encode(e); id=data.pop("id")
            await self.m.update({getattr(self.m,k):v for k,v in data.items()}).where(self.m.id==id)
        async def delete(self,id): await self.m.delete().where(self.m.id==id)
    class Uow:
        committed=False
        def repository(self,cls): return Repo(cls)
        async def commit(self): self.committed=True
    class Rollback(Exception): pass
    @asynccontextmanager
    async def factory():
        try:
            async with engine.transaction():
                uow=Uow()
                yield uow
                if not uow.committed: raise Rollback()
        except Rollback: pass
        except IntegrityConstraintViolationError as exc: raise Conflict("Database constraint violation") from exc
    async def close(): pass
    return factory,close
