from contextlib import asynccontextmanager
from copy import deepcopy
from .mapping import MODELS, validate_query
from ..domain.entities import Conflict

def factory():
    store = {cls: {} for cls in MODELS}
    class Repo:
        def __init__(self, data, cls): self.data,self.cls=data,cls
        async def get(self,id): return self.data.get(id)
        async def list(self,q):
            validate_query(self.cls,q)
            values = list(self.data.values())
            values = [e for e in values if (not q.search or any(q.search.lower() in str(getattr(e,f)).lower() for f in MODELS[self.cls][1])) and all(str(getattr(e,k))==v for k,v in q.filters)]
            values.sort(key=lambda e: e.id)
            values.sort(key=lambda e: getattr(e,q.sort),reverse=q.descending)
            return values[q.offset:q.offset+q.limit]
        async def add(self,e):
            if e.id in self.data: raise Conflict("Duplicate id")
            self.data[e.id]=e
        async def update(self,e): self.data[e.id]=e
        async def delete(self,id): del self.data[id]
    class Uow:
        def __init__(self): self.data=deepcopy(store)
        def repository(self,cls): return Repo(self.data[cls],cls)
        async def commit(self): store.update(self.data)
    @asynccontextmanager
    async def open_uow(): yield Uow()
    return open_uow
