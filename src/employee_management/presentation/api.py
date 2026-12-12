from fastapi import FastAPI, APIRouter, HTTPException, Query as Param, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from datetime import date
from decimal import Decimal
from uuid import UUID
from ..domain.entities import Department, Position, Employee, DomainError, NotFound, Conflict
from ..application.ports import Query
from ..application.use_cases import Management

class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")
class DepartmentInput(Input):
    name: str = Field(min_length=1)
    description: str = ""
class PositionInput(Input):
    title: str = Field(min_length=1)
    base_salary: Decimal = Field(ge=0, max_digits=18, decimal_places=2)
class EmployeeInput(Input):
    first_name: str = Field(min_length=1)
    last_name: str = Field(min_length=1)
    email: str
    salary: Decimal = Field(ge=0, max_digits=18, decimal_places=2)
    hire_date: date
    department_id: UUID
    position_id: UUID
    status: str = "active"

def create_api(factory=None, lifespan=None):
    app=FastAPI(title="Employee Management",version="1.0",lifespan=lifespan)
    app.state.factory=factory
    @app.exception_handler(DomainError)
    async def domain_error(request, exc):
        return JSONResponse(status_code=404 if isinstance(exc,NotFound) else 409 if isinstance(exc,Conflict) else 422,content={"detail":str(exc)})
    @app.get("/health")
    async def health(): return {"status":"ok"}
    def router(name, entity, schema):
        r=APIRouter(prefix="/api/v1/"+name,tags=[name])
        def service(request): return Management(request.app.state.factory,entity)
        @r.post("", status_code=201)
        async def create(request: Request, body: schema): return await service(request).create(body.model_dump())
        @r.get("/{id}")
        async def get(request: Request,id: UUID): return await service(request).get(id)
        @r.get("")
        async def listing(request: Request, offset: int=Param(0,ge=0), limit: int=Param(50,ge=1,le=100), search: str="", sort: str="id", descending: bool=False, filter: list[str]=Param(default=[])):
            try:
                filters=tuple(tuple(f.split("=",1)) for f in filter)
                if any(len(f)!=2 for f in filters): raise ValueError("Filter must be field=value")
                return await service(request).list(Query(offset,limit,search,sort,descending,filters))
            except ValueError as exc: raise HTTPException(422,str(exc))
        @r.put("/{id}")
        async def update(request: Request,id: UUID,body: schema): return await service(request).update(id,body.model_dump())
        @r.delete("/{id}",status_code=204)
        async def delete(request: Request,id: UUID): await service(request).delete(id)
        return r
    for args in [("departments",Department,DepartmentInput),("positions",Position,PositionInput),("employees",Employee,EmployeeInput)]: app.include_router(router(*args))
    return app
