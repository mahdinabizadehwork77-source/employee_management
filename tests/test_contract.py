import os
import unittest
from fastapi.testclient import TestClient
from employee_management.bootstrap import app

@unittest.skipUnless(os.getenv("RUN_POSTGRES_TESTS")=="1","requires migrated PostgreSQL and installed ORM drivers")
class PostgreSQLContract(unittest.TestCase):
    def test_contract(self):
        from uuid import uuid4
        key=str(uuid4())
        with TestClient(app) as c:
            response=c.post("/api/v1/departments",json={"name":key})
            self.assertEqual(response.status_code,201,response.text)
            dep=response.json()["id"]
            pos=c.post("/api/v1/positions",json={"title":key,"base_salary":"1000"})
            self.assertEqual(pos.status_code,201,pos.text)
            position=pos.json()["id"]
            payload={"first_name":key,"last_name":"Test","email":key+"@example.org","salary":"1234.50","hire_date":"2025-01-01","department_id":dep,"position_id":position}
            create=c.post("/api/v1/employees",json=payload)
            self.assertEqual(create.status_code,201,create.text)
            id=create.json()["id"]
            try:
                self.assertEqual(c.get(f"/api/v1/employees/{id}").status_code,200)
                listed=c.get("/api/v1/employees",params={"search":key,"limit":1,"sort":"hire_date","filter":"status=active"})
                self.assertEqual(listed.status_code,200,listed.text)
                self.assertEqual(listed.json()[0]["id"],id)
                payload["status"]="inactive"
                self.assertEqual(c.put(f"/api/v1/employees/{id}",json=payload).status_code,200)
            finally:
                self.assertEqual(c.delete(f"/api/v1/employees/{id}").status_code,204)
                self.assertEqual(c.delete(f"/api/v1/departments/{dep}").status_code,204)
                self.assertEqual(c.delete(f"/api/v1/positions/{position}").status_code,204)
