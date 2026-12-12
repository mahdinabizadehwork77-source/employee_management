import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from urllib.parse import urlparse, unquote
from .mapping import MODELS, encode, decode, validate_query
from ..domain.entities import Department, Position, Employee, Conflict

async def setup(url):
    import peewee as p
    from functools import reduce
    from operator import or_
    u=urlparse(url)
    db=p.PostgresqlDatabase(u.path[1:],user=unquote(u.username or ""),password=unquote(u.password or ""),host=u.hostname,port=u.port or 5432)
    def model(cls,columns):
        meta=type("Meta",(),{"database":db,"table_name":MODELS[cls][0]})
        return type(cls.__name__+"Row",(p.Model,),{"Meta":meta,"id":p.UUIDField(primary_key=True),**columns})
    models={
        Department:model(Department,{"name":p.TextField(),"description":p.TextField()}),
        Position:model(Position,{"title":p.TextField(),"base_salary":p.DecimalField(18,2)}),
        Employee:model(Employee,{"first_name":p.TextField(),"last_name":p.TextField(),"email":p.TextField(),"salary":p.DecimalField(18,2),"hire_date":p.DateField(),"department_id":p.UUIDField(),"position_id":p.UUIDField(),"status":p.TextField()})
    }
    class Repo:
        def __init__(self,run,cls): self.run,self.cls,self.m=run,cls,models[cls]
        async def get(self,id):
            def op():
                r=self.m.get_or_none(self.m.id==id)
                return decode(self.cls,r.__data__) if r else None
            return await self.run(op)
        async def list(self,q):
            validate_query(self.cls,q)
            def op():
                query=self.m.select()
                if q.search: query=query.where(reduce(or_,(getattr(self.m,f).contains(q.search) for f in MODELS[self.cls][1])))
                for k,v in q.filters: query=query.where(getattr(self.m,k).cast("text")==v)
                sort=getattr(self.m,q.sort)
                return [decode(self.cls,r) for r in query.order_by(sort.desc() if q.descending else sort.asc(),self.m.id).offset(q.offset).limit(q.limit).dicts()]
            return await self.run(op)
        async def add(self,e): await self.run(lambda:self.m.create(**encode(e)))
        async def update(self,e):
            data=encode(e); id=data.pop("id")
            await self.run(lambda:self.m.update(**data).where(self.m.id==id).execute())
        async def delete(self,id): await self.run(lambda:self.m.delete().where(self.m.id==id).execute())
    class Uow:
        def __init__(self,run): self.run,self.committed=run,False
        def repository(self,cls): return Repo(self.run,cls)
        async def commit(self): self.committed=True
    @asynccontextmanager
    async def factory():
        with ThreadPoolExecutor(max_workers=1) as worker:
            async def run(fn): return await asyncio.get_running_loop().run_in_executor(worker,fn)
            await run(db.connect)
            tx=db.atomic()
            await run(tx.__enter__)
            uow=Uow(run)
            try:
                yield uow
                if uow.committed: await run(lambda:tx.__exit__(None,None,None))
                else: await run(lambda:tx.__exit__(RuntimeError,RuntimeError("Rollback"),None))
            except BaseException as exc:
                await run(lambda:tx.__exit__(type(exc),exc,exc.__traceback__))
                if isinstance(exc,p.IntegrityError): raise Conflict("Database constraint violation") from exc
                raise
            finally: await run(db.close)
    async def close(): pass
    return factory,close
