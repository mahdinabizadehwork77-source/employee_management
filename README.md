# Employee Management

FastAPI + PostgreSQL sample with Clean Architecture and interchangeable persistence adapters.

## Run
```sh
docker compose up --build
# Open http://localhost:8000/docs
```
For a local Python 3.12 environment:
```sh
python -m venv .venv
pip install '.[dev]'
export DATABASE_URL=postgresql://employee:employee@localhost:5432/employee
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f migrations/001_initial.sql
export ORM_PROVIDER=raw_sql
uvicorn employee_management.main:app --reload
```
Activate the virtual environment before installing. The SQL migration is versioned and applied automatically only on a fresh PostgreSQL Docker volume. Apply later migrations explicitly in order.

## Architecture
- Domain: standard-library dataclasses and business invariants.
- Application: use cases and repository/unit-of-work protocols.
- Infrastructure: mapping and database adapters, no business workflows.
- Presentation: FastAPI HTTP schemas, error mapping and routes.
- Bootstrap: composition root and resource lifetimes.
Dependencies point inward; providers are selected only at the composition root.

## Providers
Set ORM_PROVIDER to one of raw_sql, sqlalchemy, sqlmodel, tortoise, peewee, piccolo. The optional memory provider is for local smoke tests, not production. Each PostgreSQL provider uses the same schema; Peewee's synchronous calls are dispatched to a dedicated thread per transaction.
**Verification status:** Only domain, dependency direction and in-memory HTTP tests have been executed in the development workspace. PostgreSQL adapters are experimental until the CI matrix passes; particularly ORM version compatibility, transaction semantics, filtering and ordering equivalence require verification.

## Resources
Each of /api/v1/employees, /api/v1/departments, /api/v1/positions supports POST, GET list, GET /{id}, PUT /{id}, DELETE /{id}. PUT is full replacement. Lists support search, offset, limit (1–100), sort, descending and repeated filter=field=value. Salary values are decimals; IDs use UUID. Foreign key deletion is restricted by PostgreSQL.

## Tests
```sh
python -m unittest discover -s tests -v
RUN_POSTGRES_TESTS=1 ORM_PROVIDER=raw_sql python -m unittest discover -s tests -v
```
CI runs the PostgreSQL contract against each of six providers. Set up a fresh migrated database before running integration tests.
Benchmark against a running API: python benchmarks/run.py --requests 500. Use matching seeded datasets and server hardware. Reported memory is HTTP client memory, not database or server memory; this is a basic sequential HTTP benchmark, not a comprehensive ORM performance comparison.

## Scope
Demonstration project: no authentication or authorization, no production deployment guarantees. Do not expose employee or salary data publicly. Default database credentials are development-only.
