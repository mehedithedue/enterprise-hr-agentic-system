/** The shapes in docs/API.md. When a field changes there, change it here. */

export type Role = "employee" | "manager" | "hr_admin" | "system_admin";

export interface Me {
  id: string;
  name: string;
  email: string;
  role: Role;
  must_change_password: boolean;
  permissions: string[];
}

export interface Profile {
  id: string;
  name: string;
  job_title: string;
  department: string;
  manager_name: string | null;
  phone: string | null;
  address: string | null;
}

export interface Account {
  id: string;
  employee_id: string;
  name: string;
  job_title: string;
  email: string;
  role: Role;
  active: boolean;
  must_change_password: boolean;
  can_change: boolean;
}

export interface AccountWithPassword {
  account: Account;
  temporary_password: string;
}

export interface Candidate {
  id: string;
  name: string;
  job_title: string;
}

export interface List<Item> {
  items: Item[];
  next_cursor: string | null;
}
