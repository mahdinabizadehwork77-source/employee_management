import unittest
from fastapi.testclient import TestClient
from employee_management.infrastructure.memory import factory
from employee_management.presentation.api import create_api

class ApiTest(unittest.TestCase):
    def test_crud(self):
        with TestClient(create_api(factory())) as c:
            self.assertEqual(c.get("/health").status_code,200)
            dep=c.post("/api/v1/departments",json={"name":"Engineering"}).json()
            pos=c.post("/api/v1/positions",json={"title":"Developer","base_salary":"1000"}).json()
            data={"first_name":"Ada","last_name":"Lovelace","email":"ada@example.org","salary":"1200","hire_date":"2025-01-01","department_id":dep["id"],"position_id":pos["id"]}
            response=c.post("/api/v1/employees",json=data)
            self.assertEqual(response.status_code,201,response.text)
            id=response.json()["id"]
            self.assertEqual(len(c.get("/api/v1/employees?search=ada").json()),1)
            data["status"]="inactive"
            self.assertEqual(c.put(f"/api/v1/employees/{id}",json=data).status_code,200)
            self.assertEqual(c.get(f"/api/v1/employees/{id}").json()["status"],"inactive")
            self.assertEqual(c.delete(f"/api/v1/employees/{id}").status_code,204)
            self.assertEqual(c.get(f"/api/v1/employees/{id}").status_code,404)
