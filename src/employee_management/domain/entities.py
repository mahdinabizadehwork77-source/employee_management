from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

class DomainError(ValueError): pass
class NotFound(DomainError): pass
class Conflict(DomainError): pass

@dataclass(frozen=True)
class Department:
    id: UUID
    name: str
    description: str = ""
    def __post_init__(self):
        if not self.name.strip(): raise DomainError("Name is required")

@dataclass(frozen=True)
class Position:
    id: UUID
    title: str
    base_salary: Decimal
    def __post_init__(self):
        if not self.title.strip() or self.base_salary < 0: raise DomainError("Invalid position")

@dataclass(frozen=True)
class Employee:
    id: UUID
    first_name: str
    last_name: str
    email: str
    salary: Decimal
    hire_date: date
    department_id: UUID
    position_id: UUID
    status: str = "active"
    def __post_init__(self):
        if not self.first_name.strip() or not self.last_name.strip(): raise DomainError("Name is required")
        if "@" not in self.email or self.salary < 0: raise DomainError("Invalid email or salary")
        if self.status not in {"active", "inactive"}: raise DomainError("Invalid status")
