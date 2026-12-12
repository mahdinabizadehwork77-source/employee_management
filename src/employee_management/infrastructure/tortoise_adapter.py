from contextlib import asynccontextmanager
from .mapping import MODELS, encode, decode, validate_query
from ..domain.entities import Department, Position, Employee, Conflict

async def setup(url):
    from tortoise import Tortoise, fields, Model
    from tortoise.transactions import in_transaction
    from tortoise.exceptions import IntegrityError
    from tortoise.expressions import Q
    def model(cls, columns):
        meta=type("Meta",(),{"table":MODELS[cls][0]})
        return type(cls.__name__+"Row",(Model,),{"__module__":__name__,"Meta":meta,"id":fields.UUIDField(pk=True),**columns})
    models={
        Department:model(Department,{"name":fields.TextField(),"description":fields.TextField()}),
        Position:model(Position,{"title":fields.TextField(),"base_salary":fields.DecimalField(18,2)}),
        Employee:model(Employee,{"first_name":fields.TextField(),"last_name":fields.TextField(),"email":fields.TextField(),"salary":fields.DecimalField(18,2),"hire_date":fields.DateField(),"department_id":fields.UUIDField(),"position_id":fields.UUIDField(),"status":fields.TextField()})
    }
    globals().update({m.__name__:m for m in models.values()})
    await Tortoise.init(db_url=url,modules={"models":[__name__]})
    class Repo:
        def __init__(self,conn,cls): self.conn,self.cls,self.model=conn,cls,models[cls]
        async def get(self,id):
            rows=await self.model.filter(id=id).using_db(self.conn).limit(1).values()
            row=rows[0] if rows else None
            return decode(self.cls,row) if row else None
        async def list(self,q):
            validate_query(self.cls,q)
            query=self.model.all().using_db(self.conn)
            if q.search: query=query.filter(Q(*(Q(**{f+"__icontains":q.search}) for f in MODELS[self.cls][1]),join_type="OR"))
            if q.filters: query=query.filter(**dict(q.filters))
            rows=await query.order_by(("-" if q.descending else "")+q.sort,"id").offset(q.offset).limit(q.limit).values()
            return [decode(self.cls,r) for r in rows]
        async def add(self,e): await self.model.create(using_db=self.conn,**encode(e))
        async def update(self,e):
            data=encode(e); id=data.pop("id")
            await self.model.filter(id=id).using_db(self.conn).update(**data)
        async def delete(self,id): await self.model.filter(id=id).using_db(self.conn).delete()
    class Uow:
        def __init__(self,conn): self.conn,self.committed=conn,False
        def repository(self,cls): return Repo(self.conn,cls)
        async def commit(self): self.committed=True
    class Rollback(Exception): pass
    @asynccontextmanager
    async def factory():
        try:
            async with in_transaction() as conn:
                uow=Uow(conn)
                yield uow
                if not uow.committed: raise Rollback()
        except Rollback: pass
        except IntegrityError as exc: raise Conflict("Database constraint violation") from exc
    return factory,Tortoise.close_connections
