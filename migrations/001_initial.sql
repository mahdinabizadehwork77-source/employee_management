CREATE TABLE IF NOT EXISTS departments (
 id UUID PRIMARY KEY, name TEXT NOT NULL UNIQUE, description TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS positions (
 id UUID PRIMARY KEY, title TEXT NOT NULL UNIQUE, base_salary NUMERIC(18,2) NOT NULL CHECK (base_salary >= 0)
);
CREATE TABLE IF NOT EXISTS employees (
 id UUID PRIMARY KEY, first_name TEXT NOT NULL, last_name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
 salary NUMERIC(18,2) NOT NULL CHECK (salary >= 0), hire_date DATE NOT NULL,
 department_id UUID NOT NULL REFERENCES departments(id), position_id UUID NOT NULL REFERENCES positions(id),
 status TEXT NOT NULL CHECK (status IN ('active','inactive'))
);
CREATE INDEX IF NOT EXISTS employee_department_idx ON employees(department_id);
CREATE INDEX IF NOT EXISTS employee_position_idx ON employees(position_id);
