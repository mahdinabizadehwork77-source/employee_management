import unittest
from uuid import uuid4
from decimal import Decimal
from employee_management.domain.entities import Department, Position, DomainError
class DomainTest(unittest.TestCase):
    def test_invalid_department(self):
        with self.assertRaises(DomainError): Department(uuid4()," ")
    def test_invalid_salary(self):
        with self.assertRaises(DomainError): Position(uuid4(),"Developer",Decimal("-1"))
