from dataclasses import asdict, fields
from ..domain.entities import Department, Position, Employee
from uuid import UUID
from decimal import Decimal
from datetime import date
MODELS = {Department: ("departments", ("name", "description")), Position: ("positions", ("title",)), Employee: ("employees", ("first_name", "last_name", "email"))}

def encode(entity): return asdict(entity)
def decode(cls, row):
    data = {}
    for field in fields(cls):
        value = row[field.name]
        if field.type is UUID: value = UUID(str(value))
        elif field.type is Decimal: value = Decimal(str(value))
        elif field.type is date and isinstance(value, str): value = date.fromisoformat(value)
        data[field.name] = value
    return cls(**data)

def validate_query(cls, q):
    names = {f.name for f in fields(cls)}
    if q.sort not in names or any(k not in names for k, _ in q.filters):
        raise ValueError("Invalid sort or filter field")
    if q.offset < 0 or not 1 <= q.limit <= 100: raise ValueError("Invalid pagination")
