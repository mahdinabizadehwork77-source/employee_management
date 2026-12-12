import os
from contextlib import asynccontextmanager
from .presentation.api import create_api

@asynccontextmanager
async def lifespan(app):
    provider=os.getenv("ORM_PROVIDER","raw_sql")
    url=os.getenv("DATABASE_URL","postgresql://employee:employee@localhost:5432/employee")
    if provider=="raw_sql":
        import asyncpg
        from .infrastructure.raw_sql import factory
        pool=await asyncpg.create_pool(url)
        app.state.factory=factory(pool)
        try: yield
        finally: await pool.close()
    elif provider in {"sqlalchemy","sqlmodel"}:
        from sqlalchemy.ext.asyncio import create_async_engine
        from .infrastructure.sqlalchemy_adapter import factory
        engine=create_async_engine(url.replace("postgresql://","postgresql+asyncpg://",1))
        try:
            app.state.factory, initialize=factory(engine,provider=="sqlmodel")
            await initialize()
            yield
        finally: await engine.dispose()
    elif provider in {"tortoise","peewee","piccolo"}:
        from importlib import import_module
        module=import_module(f".infrastructure.{provider}_adapter",__package__)
        app.state.factory, close=await module.setup(url)
        try: yield
        finally: await close()
    elif provider=="memory":
        from .infrastructure.memory import factory
        app.state.factory=factory()
        yield
    else:
        raise ValueError("Unsupported ORM_PROVIDER: "+provider)

app=create_api(lifespan=lifespan)
