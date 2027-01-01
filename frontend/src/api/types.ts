import type { ChatMessage } from "../features/assistant/chat";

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

export interface Holiday {
  day: string;
  name: string;
}

export interface YearBalance {
  year: number;
  balances: LeaveBalance[];
  holidays: Holiday[];
}

export interface LeaveDates {
  leave_type: LeaveType;
  start_date: string;
  end_date: string;
}

/** With `replaces_id`, these are new dates for that request. */
export interface NewLeaveDates extends LeaveDates {
  replaces_id?: string;
}

export interface LeaveCheck {
  working_days: number;
  allowed: boolean;
  problems: { code: string; message: string }[];
}

export interface Person {
  id: string;
  name: string;
}

export type LeaveAction =
  | "withdraw"
  | "change_dates"
  | "decide"
  | "assign_approver"
  | "override_approve"
  | "override_reject";

export interface LeaveRequest extends LeaveDates {
  id: string;
  status: "draft" | "submitted" | "pending_approval" | "approved" | "rejected" | "withdrawn";
  working_days: number;
  note: string | null;
  requester: Person;
  approver: Person | null;
  replaces: { id: string; start_date: string; end_date: string } | null;
  decision: {
    decided_by: Person;
    decided_at: string;
    comment: string | null;
    is_override: boolean;
  } | null;
  /** What this person can do with it now. */
  actions: LeaveAction[];
  submitted_at: string | null;
}

export interface Notification {
  id: string;
  text: string;
  created_at: string;
  read: boolean;
}

export interface AuditRecord {
  id: string;
  at: string;
  actor: Person | null;
  action: string;
  record_type: string;
  record_id: string | null;
  result: "allowed" | "denied" | "failed";
  reason: string | null;
}

export type TicketCategory = "policy" | "leave" | "payroll" | "other";
export type TicketStatus = "open" | "in_progress" | "resolved";

export interface Ticket {
  id: string;
  reference: string;
  requester: Person;
  category: TicketCategory;
  summary: string;
  status: TicketStatus;
  reply: string | null;
  created_at: string;
}

export type PolicyCategory =
  | "leave"
  | "attendance"
  | "benefits"
  | "conduct"
  | "onboarding"
  | "other";
export type Readers = "everyone" | "managers" | "hr";

export interface Policy {
  id: string;
  title: string;
  category: PolicyCategory;
  version: string;
  effective_date: string;
  readers: Readers;
  status: "draft" | "published" | "retired";
  file_name: string;
  can_open: boolean;
}

export interface PolicyHit {
  policy: { id: string; title: string; version: string };
  position: number;
  number: string | null;
  heading: string;
  page: number;
  score: number;
  found_by: ("semantic" | "keyword" | "metadata")[];
}

export interface PolicyHits extends List<PolicyHit> {
  limited: boolean;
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

export interface ChatSummary {
  id: string;
  title: string | null; // Null until something is asked. The list leaves those out
  updated_at: string;
}

export interface SavedChat extends ChatSummary {
  messages: ChatMessage[]; // The same parts as the live answer
}
