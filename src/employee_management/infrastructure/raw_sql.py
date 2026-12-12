from contextlib import asynccontextmanager
from .mapping import MODELS, encode, decode, validate_query
from ..domain.entities import Conflict

class RawRepository:
    def __init__(self, conn, cls):
        self.conn, self.cls = conn, cls
        self.table, self.search_fields = MODELS[cls]

    async def get(self, id):
        row = await self.conn.fetchrow(f"SELECT * FROM {self.table} WHERE id=$1", id)
        return decode(self.cls, row) if row else None

    async def list(self, q):
        validate_query(self.cls, q)
        args, conditions = [], []
        if q.search:
            args.append(q.search)
            conditions.append("(" + " OR ".join(f"strpos(lower({f}),lower($1))>0" for f in self.search_fields) + ")")
        for key, value in q.filters:
            args.append(value)
            conditions.append(f"CAST({key} AS TEXT)=${len(args)}")
        where = " WHERE " + " AND ".join(conditions) if conditions else ""
        args.extend([q.limit, q.offset])
        rows = await self.conn.fetch(f"SELECT * FROM {self.table}{where} ORDER BY {q.sort} {'DESC' if q.descending else 'ASC'}, id LIMIT ${len(args)-1} OFFSET ${len(args)}", *args)
        return [decode(self.cls, row) for row in rows]

    async def add(self, entity):
        data = encode(entity)
        params = ",".join(f"${i+1}" for i in range(len(data)))
        await self.conn.execute(f"INSERT INTO {self.table} ({','.join(data)}) VALUES ({params})", *data.values())

    async def update(self, entity):
        data = encode(entity)
        id = data.pop("id")
        sets = ",".join(f"{key}=${i+1}" for i,key in enumerate(data))
        await self.conn.execute(f"UPDATE {self.table} SET {sets} WHERE id=${len(data)+1}", *data.values(), id)

    async def delete(self, id):
        await self.conn.execute(f"DELETE FROM {self.table} WHERE id=$1", id)

class RawUow:
    def __init__(self, conn, transaction): self.conn, self.transaction, self.committed = conn, transaction, False
    def repository(self, cls): return RawRepository(self.conn, cls)
    async def commit(self):
        await self.transaction.commit()
        self.committed = True

def factory(pool):
    import asyncpg
    @asynccontextmanager
    async def open_uow():
        async with pool.acquire() as conn:
            tx = conn.transaction()
            await tx.start()
            uow = RawUow(conn, tx)
            try: yield uow
            except asyncpg.IntegrityConstraintViolationError as exc: raise Conflict("Database constraint violation") from exc
            finally:
                if not uow.committed: await tx.rollback()
    return open_uow
