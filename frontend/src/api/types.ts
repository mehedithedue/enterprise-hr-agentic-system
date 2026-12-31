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

export type LeaveType = "annual" | "sick" | "unpaid";

export interface LeaveBalance {
  leave_type: LeaveType;
  allowance_days: number;
  carried_days: number;
  carried_expire_on: string | null;
  used_days: number;
  reserved_days: number;
  remaining_days: number;
}

export interface YearBalance {
  year: number;
  balances: LeaveBalance[];
}

export interface Payroll {
  period: string;
  gross_cents: number;
  deductions_cents: number;
  net_cents: number;
  currency: string;
  pay_date: string;
  bank_account_last4: string;
}
