import { vi } from "vitest";

import type { Account, Me, Payroll, Profile, YearBalance } from "../api/types";

export interface Call {
  route: string;
  body: unknown;
}

type Answer = { status?: number; body?: unknown } | "unreachable";
type Routes = Record<string, Answer | (() => Answer)>;

/** Answers `fetch` from a list such as `"GET /api/auth/me"`, and remembers each call. */
export function fakeServer(routes: Routes): { routes: Routes; calls: Call[] } {
  const calls: Call[] = [];

  vi.stubGlobal("fetch", async (path: string, options: RequestInit = {}) => {
    const route = `${options.method ?? "GET"} ${path}`;
    const body: unknown = typeof options.body === "string" ? JSON.parse(options.body) : undefined;
    calls.push({ route, body });

    const found = routes[route];
    if (!found) throw new Error(`The test has no answer for ${route}`);
    const answer = typeof found === "function" ? found() : found;
    if (answer === "unreachable") throw new TypeError("Failed to fetch");

    const status = answer.status ?? 200;
    return new Response(status === 204 ? null : JSON.stringify(answer.body), { status });
  });

  return { routes, calls };
}

export function refusal(status: number, code: string, message: string, fields?: object): Answer {
  return { status, body: { error: { code, message, fields } } };
}

export const notSignedIn = refusal(401, "not_signed_in", "Please sign in.");

export const sara: Me = {
  id: "sara",
  name: "Sara Khan",
  email: "sara@example.com",
  role: "employee",
  must_change_password: false,
  permissions: ["profile.read", "profile.update_contact", "leave_balance.read", "payroll.read"],
};

export const alex: Me = {
  id: "alex",
  name: "Alex Morgan",
  email: "alex@example.com",
  role: "system_admin",
  must_change_password: false,
  permissions: ["profile.read", "account.manage"],
};

export const saraProfile: Profile = {
  id: "sara",
  name: "Sara Khan",
  job_title: "Software Engineer",
  department: "Engineering",
  manager_name: "Maya Chen",
  phone: "416-555-0106",
  address: "6 Example Street, Toronto",
};

export const saraAccount: Account = {
  id: "account-sara",
  employee_id: "sara",
  name: "Sara Khan",
  job_title: "Software Engineer",
  email: "sara@example.com",
  role: "employee",
  active: true,
  must_change_password: false,
  can_change: true,
};

export const alexAccount: Account = {
  ...saraAccount,
  id: "account-alex",
  employee_id: "alex",
  name: "Alex Morgan",
  job_title: "System Administrator",
  email: "alex@example.com",
  role: "system_admin",
  can_change: false,
};

export const saraBalance: YearBalance = {
  year: 2027,
  balances: [
    {
      leave_type: "annual",
      allowance_days: 20,
      carried_days: 3,
      carried_expire_on: "2027-03-31",
      used_days: 4,
      reserved_days: 2,
      remaining_days: 17,
    },
    {
      leave_type: "sick",
      allowance_days: 10,
      carried_days: 0,
      carried_expire_on: null,
      used_days: 0,
      reserved_days: 0,
      remaining_days: 10,
    },
  ],
};

export const saraPayroll: Payroll = {
  period: "2026-12",
  gross_cents: 620000,
  deductions_cents: 148800,
  net_cents: 471200,
  currency: "CAD",
  pay_date: "2026-12-31",
  bank_account_last4: "4822",
};
